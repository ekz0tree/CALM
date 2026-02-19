# What it does
This script restores original case-sensitive password for cracked uppercase password from hashcat. More info: https://t.me/DefenseEvasion/46

# Demo
<img width="856" height="360" alt="Cover" src="https://github.com/user-attachments/assets/b0950f32-4a55-4f70-b70e-65bfb5fcbff0" />

# Usage
```
usage: calm.py [-h] [-debug] [input ...]

Restore original password using case and mutation variants.

positional arguments:
  input       Either a file or <NT_HASH> and <PASSWORD> as arguments

options:
  -h, --help  show this help message and exit
  -debug      Print debug information
```

# Examples
## NT hash and password given as arguments
```
python3 calm.py 'df59b01ae3421bbd1d4c4765f634a076' 'EANCA1S$HEX[e65452]'
```
## File in format NT_HASH:PASSWORD
```
python3 calm.py input.txt
```

# Why should I use it?
LM hash encoding process depends on OEM code page. Lower to upper case transition for ascii symbols is the same across regions, but different encodings support different chars which cause, for example, \x93 in China being interpreted as × and in Germany as ß. Moreover, symbols may be transformed to different chars.
Get more info: https://t.me/DefenseEvasion/46

# Restore original password from LM hash
## 1. Obtain both NT and LM hash
## 2. Crack LM hash with hashcat
```
hashcat -m 3000 -a 3 lm.hashes -1 ?u?d?s ?1?1?1?1?1?1?1 -i
```
⚠️ If hashcat Exhausted it means password contains non-ascii characters and we should try DES_full.hcchr or even ?b?b?b?b?b?b?b mask. It's recommended to save results to file as bytes to prevent terminal from decoding each byte to ascii
```
hashcat -m 3000 -a 3 lm.hashes ?b?b?b?b?b?b -i --outfile-format 1,3 -o out.txt
```
```
sed -i.bak 's/:\([a-f0-9]\+\)/:$HEX[\1]/' out.txt
```
```
awk -F: 'NR==FNR {a[$1]=substr($2,6,length($2)-6); next} {l=substr($0,1,16); r=substr($0,17); if(r=="aad3b435b51404ee") {if(l in a) print $0":$HEX["a[l]"]"} else {if(l in a && r in a) print $0":$HEX["a[l]"]$HEX["a[r]"]"}}' out.txt lm.hashes
```
## 3. Prepare file in format <NT_HASH>:<CRACKED_PASS>
## 4. Restore case in password
```
python3 calm.py input.txt
```

# Limitations
- Lower to uppercase transition only checked for cp437, cp850, cp852, cp866, cp1250, cp1251, cp1252 and partially for cp950, cp932, cp936, cp949. I believe most of characters in other encodings will be transformed the same and only some specific duplicates will cause script to fail.
- Hashcat cannot restore some characters for cp932 even with byte mask (probably, a bug). It's not related to this tool, but it's important to know!
