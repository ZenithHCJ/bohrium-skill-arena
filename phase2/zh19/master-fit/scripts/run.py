from pathlib import Path
try:
    from migrate import main
except ModuleNotFoundError as exc:
    req=Path(__file__).resolve().parents[1]/'requirements.txt'
    raise SystemExit(f'Missing Python module {exc.name}. Check the selected Python environment and {req}.') from None
if __name__=='__main__':main(9)
