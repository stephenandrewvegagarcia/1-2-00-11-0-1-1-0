import argparse
import os

import numpy as np
from Crypto.Cipher import AES
from Crypto.Hash import SHA256
from Crypto.Protocol.KDF import HKDF
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


def build_pair_circuit(
    bell_kind: int,
    alice_basis: int,
    bob_basis: int,
    eve_basis: int | None,
) -> QuantumCircuit:
    circuit = QuantumCircuit(2, 3)
    circuit.h(0)
    circuit.cx(0, 1)
    if bell_kind:
        circuit.z(0)
        circuit.x(1)

    if eve_basis is not None:
        if eve_basis:
            circuit.h(1)
        circuit.measure(1, 2)
        circuit.reset(1)
        with circuit.if_test((circuit.clbits[2], 1)):
            circuit.x(1)
        if eve_basis:
            circuit.h(1)

    if alice_basis:
        circuit.h(0)
    if bob_basis:
        circuit.h(1)
    circuit.measure(0, 0)
    circuit.measure(1, 1)
    return circuit


def derive_key(bits: np.ndarray, salt: bytes) -> bytes:
    bit_bytes = np.packbits(bits.astype(np.uint8)).tobytes()
    return HKDF(bit_bytes, 32, salt, SHA256, context=b"bell-pair-demo-v1")


def run_demo(
    message: str,
    shots: int,
    eve_rate: float,
    max_qber: float,
) -> int:
    rng = np.random.default_rng()
    sifted_alice: list[int] = []
    sifted_bob: list[int] = []
    settings_counts: dict[tuple[int, int, int, int], int] = {}
    for _ in range(shots):
        bell_kind = int(rng.integers(2))
        alice_basis = int(rng.integers(2))
        bob_basis = int(rng.integers(2))
        eve_basis = int(rng.integers(2)) if rng.random() < eve_rate else -1
        settings = (bell_kind, alice_basis, bob_basis, eve_basis)
        settings_counts[settings] = settings_counts.get(settings, 0) + 1

    simulator = AerSimulator()
    for (bell_kind, alice_basis, bob_basis, eve_basis), count in settings_counts.items():
        circuit = build_pair_circuit(
            bell_kind,
            alice_basis,
            bob_basis,
            eve_basis if eve_basis >= 0 else None,
        )
        counts = simulator.run(circuit, shots=count).result().get_counts()
        if alice_basis != bob_basis:
            continue
        for measured, frequency in counts.items():
            bits = measured.replace(" ", "")
            alice_bit = int(bits[-1])
            bob_bit = int(bits[-2]) ^ bell_kind
            sifted_alice.extend([alice_bit] * frequency)
            sifted_bob.extend([bob_bit] * frequency)

    if len(sifted_alice) < 320:
        print("ABORT: not enough matching-basis pairs; increase --shots.")
        return 1

    alice_bits = np.asarray(sifted_alice, dtype=np.uint8)
    bob_bits = np.asarray(sifted_bob, dtype=np.uint8)
    order = rng.permutation(len(alice_bits))
    test_count = max(64, len(order) // 4)
    test_indices, key_indices = order[:test_count], order[test_count:]

    qber = float(np.mean(alice_bits[test_indices] != bob_bits[test_indices]))
    print(f"Matching-basis pairs: {len(alice_bits)}")
    print(f"Test sample: {test_count} pairs; observed error rate: {qber:.1%}")
    if qber > max_qber:
        print("ABORT: the test sample indicates possible eavesdropping.")
        return 1

    if len(key_indices) < 256:
        print("ABORT: not enough untested bits to derive a demo key.")
        return 1
    alice_key_bits, bob_key_bits = alice_bits[key_indices], bob_bits[key_indices]
    if not np.array_equal(alice_key_bits, bob_key_bits):
        print("ABORT: key bits disagree; this demo does not implement error correction.")
        return 1

    salt = os.urandom(16)
    alice_key = derive_key(alice_key_bits, salt)
    bob_key = derive_key(bob_key_bits, salt)
    alice_cipher = AES.new(alice_key, AES.MODE_GCM)
    ciphertext, tag = alice_cipher.encrypt_and_digest(message.encode("utf-8"))
    bob_cipher = AES.new(bob_key, AES.MODE_GCM, nonce=alice_cipher.nonce)
    plaintext = bob_cipher.decrypt_and_verify(ciphertext, tag).decode("utf-8")
    print(f"Bob decrypted the message: {plaintext}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Educational Bell-pair eavesdropping and encryption simulation."
    )
    parser.add_argument(
        "--message",
        default="Hello from Alice.",
        help="message to encrypt and recover after the key test",
    )
    parser.add_argument("--shots", type=int, default=4096, help="Bell pairs to simulate")
    parser.add_argument(
        "--eve-rate",
        type=float,
        default=0.0,
        help="fraction of pairs Eve intercepts (0.0 to 1.0)",
    )
    parser.add_argument(
        "--max-qber",
        type=float,
        default=0.11,
        help="demo abort threshold for the sampled bit-error rate",
    )
    args = parser.parse_args()

    if args.shots <= 0:
        parser.error("--shots must be positive")
    if not 0 <= args.eve_rate <= 1:
        parser.error("--eve-rate must be between 0 and 1")
    if not 0 <= args.max_qber <= 1:
        parser.error("--max-qber must be between 0 and 1")

    print("Bell states: (|00> + |11>)/sqrt(2) and (|01> - |10>)/sqrt(2)")
    print("WARNING: educational simulation only; do not use its generated key for real secrets.")
    return run_demo(args.message, args.shots, args.eve_rate, args.max_qber)


if __name__ == "__main__":
    raise SystemExit(main())
