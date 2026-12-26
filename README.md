# Bell-Pair Quantum Key Demo

This repository contains an educational quantum communication and
eavesdropping simulation written in Python with Qiskit. It generates random
Bell-pair states, applies random measurement bases, optionally simulates Eve
intercepting a pair, estimates the quantum bit error rate (QBER), derives a
shared demo key, and encrypts and decrypts a message with AES-GCM.

> **Warning:** This project is for learning and demonstration only. It does
> not implement production key distribution, authentication, privacy
> amplification, or error correction. Do not use generated keys for real
> secrets.

## Features

- Simulates two Bell states:
  - `(|00> + |11>) / sqrt(2)`
  - `(|01> - |10>) / sqrt(2)`
- Uses Alice and Bob's random measurement bases to sift matching-basis pairs.
- Models an optional Eve intercept-and-resend attack.
- Aborts on too few matching pairs, a high sampled QBER, or unequal key bits.
- Derives a 256-bit key with HKDF-SHA256.
- Encrypts and decrypts a message with AES-GCM.

## Requirements

- Python 3.10 or newer
- Packages listed in `requirements.txt`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Run

```bash
python Code.py
```

The default run performs 4096 simulated shots with no Eve eavesdropping.

Available options:

```text
--message TEXT       Message for Alice to encrypt
--shots INTEGER      Number of Bell pairs to simulate (default: 4096)
--eve-rate FLOAT     Fraction of pairs Eve intercepts, from 0.0 to 1.0
--max-qber FLOAT     QBER abort threshold, from 0.0 to 1.0 (default: 0.11)
```

Example with an eavesdropping rate:

```bash
python Code.py --shots 8192 --eve-rate 0.20 --message "Quantum demo"
```

Example output:

```text
Bell states: (|00> + |11>)/sqrt(2) and (|01> - |10>)/sqrt(2)
WARNING: educational simulation only; do not use its generated key for real secrets.
Matching-basis pairs: 2033
Test sample: 508 pairs; observed error rate: 0.0%
Bob decrypted the message: Hello from Alice.
```

## How It Works

1. Each shot randomly selects a Bell state, Alice's basis, and Bob's basis.
2. Eve optionally measures one qubit and resets it when selected.
3. Only pairs measured in the same basis are retained.
4. A random subset of sifted bits is tested for mismatches.
5. If the QBER is below the configured threshold, remaining bits are used to
   derive separate Alice and Bob keys.
6. Alice encrypts the message and Bob verifies and decrypts it.

## Conversation Summary

This project was developed in a conversation in VS Code through Copilot SDK.
The starting point was a small Qiskit example that created a two-qubit circuit
and printed measurement counts. The conversation expanded the example into
`Code.py` with command-line arguments, Bell-state variation, matching-basis
sifting, optional Eve interception, QBER sampling, HKDF key derivation,
AES-GCM encryption/decryption, input validation, and an educational warning.

Supporting project information was also added: Python dependencies in
`requirements.txt`, an MIT license, and this README. The implementation was
run locally with the project virtual environment and successfully completed a
4096-shot demo with no eavesdropper.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
