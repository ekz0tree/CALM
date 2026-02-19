import sys
import hashlib
import itertools
import re
import json
from argparse import ArgumentParser

def nt_hash(pwd):
    try:
        return hashlib.new('md4', pwd.encode('utf-16le')).hexdigest().lower()
    except Exception:
        return None

ENCODINGS = [
    'utf-8',
    'cp437',
    'cp850',
    'cp866',
    'cp852',
    'cp1250',
    'cp1251',
    'cp1252',
    'cp950',
    'cp932',
    'cp936',
    'cp949'
]

try:
    with open('mutation_map.json', encoding='utf-8') as f:
        MUTATION_MAP = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    MUTATION_MAP = {}
    print('Mutation map not loaded (file missing or invalid JSON)', file=sys.stderr)

def merge_hex_parts(s):
    pattern = r'\$HEX\[([0-9a-fA-F]+)\]\$HEX\[([0-9a-fA-F]+)\]'
    while re.search(pattern, s):
        s = re.sub(pattern, r'$HEX[\1\2]', s)
    return s

def _decode_hex_part(hex_str, encoding):
    try:
        return bytes.fromhex(hex_str).decode(encoding)
    except (ValueError, UnicodeDecodeError) as e:
        raise ValueError(f"Hex decode failed with {encoding}: {e}")

def decode_hex_string(s, encoding):
    s = merge_hex_parts(s)
    try:
        return re.sub(r'\$HEX\[([0-9a-fA-F]+)\]', lambda m: _decode_hex_part(m.group(1), encoding), s)
    except ValueError:
        return None

def generate_case_variants(pwd):
    alpha_positions = [i for i, ch in enumerate(pwd) if ch.isalpha()]
    if not alpha_positions:
        yield pwd
        return
    options = []
    for i, ch in enumerate(pwd):
        if i in alpha_positions:
            options.append(list({ch, ch.swapcase()}))
        else:
            options.append([ch])
    for combo in itertools.product(*options):
        yield ''.join(combo)

def generate_mutation_variants(pwd):
    if not MUTATION_MAP:
        yield pwd
        return
    options = []
    for ch in pwd:
        variants = {ch}
        if ch in MUTATION_MAP:
            variants.update(MUTATION_MAP[ch])
        uc = ch.swapcase()
        if uc in MUTATION_MAP:
            variants.update(MUTATION_MAP[uc])
        options.append(list(variants))
    for combo in itertools.product(*options):
        yield ''.join(combo)

def process_pair(hash_input, password_input, debug=False):
    hash_input = hash_input.lower().strip()
    pwd_raw = password_input.strip()
    candidates = []
    if '$HEX[' not in pwd_raw:
        candidates = [pwd_raw]
    else:
        for enc in ENCODINGS:
            dec = decode_hex_string(pwd_raw, enc)
            if dec is not None:
                candidates.append(dec)
                if debug:
                    print(f"[debug] Decoded with {enc}: {dec}")
        if not candidates:
            candidates = [pwd_raw]

    for candidate in candidates:
        for variant in generate_case_variants(candidate):
            if nt_hash(variant) == hash_input:
                return (hash_input, variant, True)
        for variant in generate_mutation_variants(candidate):
            if nt_hash(variant) == hash_input:
                return (hash_input, variant, True)

    fallback = candidates[0] if candidates else pwd_raw
    return (hash_input, fallback, False)

def main():
    parser = ArgumentParser(description='Restore original password using case and mutation variants.')
    parser.add_argument('-debug', action='store_true', help='Print debug information')
    parser.add_argument('input', nargs='*', help='Either a file or <NT_HASH> <PASSWORD> as arguments')
    args = parser.parse_args()

    pairs = []
    if len(args.input) == 1:
        try:
            with open(args.input[0], 'r', encoding='utf-8', errors='ignore') as f:
                for line in f:
                    line = line.strip()
                    if not line or ':' not in line:
                        continue
                    h, p = line.split(':', 1)
                    pairs.append((h.strip(), p.strip()))
        except FileNotFoundError:
            print(f"Error: File '{args.input[0]}' not found.")
            sys.exit(1)
    elif len(args.input) == 2:
        pairs.append((args.input[0].strip(), args.input[1].strip()))
    else:
        parser.print_help()
        sys.exit(1)

    results = [process_pair(h, p, args.debug) for h, p in pairs]

    success = [(h, p) for h, p, s in results if s]
    fail = [(h, p) for h, p, s in results if not s]

    if success:
        print("\033[92mSuccessfully restored:\033[0m")
        for h, p in success:
            print(f"\033[92m{h}:{p}\033[0m")
    if fail:
        if success:
            print()
        print("\033[91mCannot restore:\033[0m")
        for h, p in fail:
            print(f"\033[91m{h}:{p}\033[0m")

if __name__ == '__main__':
    main()