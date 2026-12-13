#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify projection coverage, release hashes and exact upstream reconstruction."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET

COUNT = re.compile(rb'(\bnumber_of_wfc\s*=\s*")([0-9]+)(")')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify(root, upstream=None):
    audit = json.loads((root / 'projection_audit.json').read_text())
    for family in audit['families']:
        expected = {n for n in audit['files'] if n.startswith(family + '/')}
        actual = {p.relative_to(root).as_posix() for p in (root / family).glob('*.upf')}
        if actual != expected:
            raise ValueError('UPF inventory mismatch: ' + family)
    changed = 0
    for name, entry in audit['files'].items():
        data = (root / name).read_bytes()
        if digest(data) != entry['sha256']:
            raise ValueError('Changed release file: ' + name)
        tree = ET.fromstring(data[:data.index(b'</UPF>') + 6])
        soc = entry['relativistic'] == 'full'
        if soc:
            spin = tree.find('PP_SPIN_ORB')
            beta = {(int(x.get('lll')), float(x.get('jjj'))) for x in spin
                    if x.tag.startswith('PP_RELBETA')}
            chi = {(int(x.get('lchi')), float(x.get('jchi'))) for x in spin
                   if x.tag.startswith('PP_RELWFC')}
        else:
            beta = {(int(x.get('angular_momentum')), None) for x in tree.find('PP_NONLOCAL')
                    if x.tag.startswith('PP_BETA')}
            chi = {(int(x.get('l')), None) for x in tree.find('PP_PSWFC')}
        if not beta or not beta.issubset(chi):
            raise ValueError('Incomplete analysis channels: ' + name)
        restored = data
        first = entry['original_number_of_wfc'] + 1
        for index in range(first, first + len(entry['added_channels'])):
            tag = str(index).encode()
            pattern = rb'\n<PP_CHI\.' + tag + rb'\b[^>]*>.*?</PP_CHI\.' + tag + rb'>\n'
            restored, count = re.subn(pattern, b'', restored, flags=re.S)
            if count != 1:
                raise ValueError('Ambiguous added orbital: ' + name)
            if soc:
                pattern = rb'\n<PP_RELWFC\.' + tag + rb'\b[^>]*/>\n'
                restored, count = re.subn(pattern, b'', restored)
                if count != 1:
                    raise ValueError('Ambiguous added SOC label: ' + name)
        restored = COUNT.sub(lambda m: m[1] + str(first - 1).encode() + m[3], restored)
        if digest(restored) != entry['source_sha256']:
            raise ValueError('Original operators/orbitals not preserved: ' + name)
        if upstream is not None and restored != (upstream / name).read_bytes():
            raise ValueError('Upstream checkout mismatch: ' + name)
        changed += bool(entry['added_channels'])
    qualification = json.loads((root / 'projection_qualification.json').read_text())
    if set(qualification['families']) != set(audit['families']):
        raise ValueError('Missing qualified collection')
    warnings = []
    for family, record in qualification['families'].items():
        expected = {n.split('/', 1)[1] for n, e in audit['files'].items()
                    if n.startswith(family + '/') and e['added_channels']}
        if record['status'] != 'passed' or set(record['checks']) != expected:
            raise ValueError('Incomplete native qualification: ' + family)
        if record['manifest_sha256'] != audit['families'][family]['manifest_sha256']:
            raise ValueError('Qualification revision mismatch: ' + family)
        for name, check in record['checks'].items():
            entry = audit['files'][family + '/' + name]
            if (check['status'] != 'passed' or check['source_sha256'] != entry['source_sha256']
                    or check['patched_sha256'] != entry['sha256']):
                raise ValueError('Native qualification mismatch: ' + name)
            for key in ('total_energy_difference_Ha', 'max_eigenvalue_difference_Ha'):
                if not math.isfinite(check[key]) or not 0 <= check[key] <= 1e-7:
                    raise ValueError('Native equivalence failed: ' + name)
            if check.get('upstream_spectrum_warning'):
                warnings.append(family + '/' + name)
    return dict(status='passed', files=len(audit['files']), modified=changed,
                unchanged=len(audit['files'])-changed,
                upstream_files_requiring_physical_validation=warnings)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, help='Optional clean pinned upstream checkout')
    args = parser.parse_args()
    print(json.dumps(verify(Path(__file__).resolve().parent, args.upstream)))
