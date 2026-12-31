"""Try three controller inputs from the same frame, then play one of them."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from protocol import Bloodnes, probe


def main():
    # The test cartridge copies player one's buttons to RAM address $01.
    with TemporaryDirectory() as folder:
        rom = Path(folder) / "controller.nes"
        rom.write_bytes(probe())
        with Bloodnes(rom) as nes:
            buttons = ["Left", "Right", "Right+A"]
            paths = [[{"frames": 12, "p1": key}] for key in buttons]
            start = nes.export_state()
            predictions = nes.predict(paths, watch=[1])
            if nes.export_state() != start:
                raise RuntimeError("Prediction changed the live machine")

            values = [result["watched"][0] for result in predictions]
            for key, value in zip(buttons, values):
                print(f"{key:7}  RAM[$01] = 0x{value:02X}")

            # Find the input that sets both the Right (bit 7) and A (bit 0) flags.
            choice = values.index(0x81)
            actual = nes.run(paths[choice], watch=[1])
            if actual != predictions[choice]:
                raise RuntimeError("The live run diverged from the prediction")
            print(f"Played {buttons[choice]} for 12 frames. Prediction matched.")


if __name__ == "__main__":
    main()
