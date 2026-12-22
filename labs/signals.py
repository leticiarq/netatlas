"""Synthetic examples of sampling, channel capacity and line coding."""

from math import log2, sin, tau


def main() -> None:
    """Print reproducible examples without accessing a network."""
    frequency_hz = 1000
    for sample_rate_hz in (1500, 2500):
        samples = [
            round(sin(tau * frequency_hz * index / sample_rate_hz), 3)
            for index in range(8)
        ]
        print(f"Amostragem {sample_rate_hz} Hz: {samples}")
    bandwidth_hz = 3000
    levels = 4
    snr_linear = 100
    print(f"Nyquist ideal: {2 * bandwidth_hz * log2(levels):.0f} bit/s")
    print(f"Shannon ideal: {bandwidth_hz * log2(1 + snr_linear):.0f} bit/s")
    bits = "10110010"
    print(f"NRZ-L para {bits}: {[1 if bit == '1' else -1 for bit in bits]}")


if __name__ == "__main__":
    main()
