"""Envoie des relevés à l'API pour remplir le journal des prédictions (logs/predictions.jsonl).

Usage : python -m maintai.simulate --key demo123
        python -m maintai.simulate --key demo123 --hotter 15     (machines 15 °C plus chaudes : dérive)
        python -m maintai.simulate --url http://192.168.1.20:8000 --key demo123
"""
import argparse
import os
import sys

from maintai.client import MaintaiClient
from maintai.config import FEATURES
from maintai.dataset import make_dataset


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m maintai.simulate")
    p.add_argument("--url", default=os.getenv("MAINTAI_API_URL", "http://localhost:8000"))
    p.add_argument("--key", default=os.getenv("MAINTAI_API_KEY"))
    p.add_argument("--n", type=int, default=50, help="nombre de relevés envoyés")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--hotter", type=float, default=0.0, help="°C ajoutés à chaque température")
    args = p.parse_args(argv or [])

    readings = make_dataset(args.n, args.seed)[FEATURES]
    readings["temperature_c"] = (readings["temperature_c"] + args.hotter).clip(upper=150)
    api = MaintaiClient(args.url, api_key=args.key)
    alerts = sum(api.predict(row)["alert"] for row in readings.to_dict("records"))
    print(f"{args.n} relevés envoyés à {args.url} : {alerts} alertes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
