import argparse
from braket.aws import AwsDevice
from braket.circuits import Circuit
from braket.devices import LocalSimulator


def build_bell_circuit() -> Circuit:
    """Create a 2-qubit Bell state (|00> + |11>) / sqrt(2)."""
    circuit = Circuit()
    circuit.h(0)        # Put qubit 0 into superposition
    circuit.cnot(0, 1)  # Entangle qubit 1 with qubit 0
    return circuit


def run_local(circuit: Circuit, shots: int) -> dict[str, int]:
    device = LocalSimulator()
    result = device.run(circuit, shots=shots).result()
    return dict(result.measurement_counts)


def run_sv1(circuit: Circuit, shots: int, s3_bucket: str, s3_prefix: str) -> dict[str, int]:
    # SV1 is an on-demand state-vector simulator (writes results to S3)
    device = AwsDevice("arn:aws:braket:::device/quantum-simulator/amazon/sv1")
    task = device.run(circuit, s3_destination_folder=(s3_bucket, s3_prefix), shots=shots)
    result = task.result()
    return dict(result.measurement_counts)


def main() -> None:
    parser = argparse.ArgumentParser(description="Beginner Amazon Braket Bell state project")
    parser.add_argument("--shots", type=int, default=1000, help="Number of circuit executions")
    parser.add_argument(
        "--backend",
        choices=["local", "sv1"],
        default="local",
        help="Use free local simulator or AWS SV1 simulator",
    )
    parser.add_argument("--bucket", default="", help="S3 bucket name (required for sv1)")
    parser.add_argument("--prefix", default="braket-bell-demo", help="S3 key prefix for sv1")
    args = parser.parse_args()

    circuit = build_bell_circuit()
    print("Circuit diagram:")
    print(circuit)

    if args.backend == "local":
        counts = run_local(circuit, args.shots)
    else:
        if not args.bucket:
            raise SystemExit("--bucket is required when --backend sv1 is selected")
        counts = run_sv1(circuit, args.shots, args.bucket, args.prefix)

    total = sum(counts.values())
    correlated = counts.get("00", 0) + counts.get("11", 0)
    correlation_rate = (correlated / total) * 100 if total else 0.0

    print(f"\nBackend: {args.backend} | Shots: {total}")
    for state, count in sorted(counts.items()):
        print(f"  {state}: {count} ({count / total * 100:.1f}%)")
    print(f"Entangled agreement (00 + 11): {correlation_rate:.1f}%")


if __name__ == "__main__":
    main()

#pip install -r requirements.txt
#python main.py --shots 1000
