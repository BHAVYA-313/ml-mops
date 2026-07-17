import argparse
import json
import logging
import os
import sys
import time

import numpy as np
import pandas as pd
import yaml


def setup_logging(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        filemode="w"
    )


def write_metrics(output_file, metrics):
    with open(output_file, "w") as f:
        json.dump(metrics, f, indent=4)


def load_config(config_file):
    if not os.path.exists(config_file):
        raise FileNotFoundError("Config file not found.")

    with open(config_file, "r") as f:
        config = yaml.safe_load(f)

    required = ["seed", "window", "version"]

    for key in required:
        if key not in config:
            raise ValueError(f"Missing required config key: {key}")

    if not isinstance(config["window"], int):
        raise ValueError("Window must be an integer.")

    if config["window"] <= 0:
        raise ValueError("Window must be greater than zero.")

    return config


def load_dataset(csv_file):

    if not os.path.exists(csv_file):
        raise FileNotFoundError("Input CSV file not found.")

    if os.path.getsize(csv_file) == 0:
        raise ValueError("Input CSV is empty.")

    try:

        df = pd.read_csv(csv_file)

        # Handle malformed CSV where everything is stored in one column
        if len(df.columns) == 1:

            header = df.columns[0].replace('"', "").split(",")

            rows = (
                df.iloc[:, 0]
                .astype(str)
                .str.replace('"', "", regex=False)
                .str.split(",", expand=True)
            )

            rows.columns = header

            df = rows

    except Exception as e:
        raise ValueError(f"Invalid CSV format: {e}")

    if df.empty:
        raise ValueError("CSV contains no rows.")

    df.columns = [c.strip() for c in df.columns]

    if "close" not in df.columns:
        raise ValueError("Missing required column: close")

    df["close"] = pd.to_numeric(df["close"], errors="coerce")

    if df["close"].isnull().all():
        raise ValueError("Column 'close' contains no numeric values.")

    return df


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)

    args = parser.parse_args()

    setup_logging(args.log_file)

    version = "unknown"

    start = time.perf_counter()

    logging.info("========== JOB START ==========")

    try:

        config = load_config(args.config)

        seed = config["seed"]
        window = config["window"]
        version = config["version"]

        np.random.seed(seed)

        logging.info(f"Config Loaded")
        logging.info(f"Seed: {seed}")
        logging.info(f"Window: {window}")
        logging.info(f"Version: {version}")

        df = load_dataset(args.input)

        logging.info(f"Rows Loaded: {len(df)}")

        logging.info("Computing rolling mean")

        df["rolling_mean"] = df["close"].rolling(window=window).mean()

        logging.info("Generating signals")

        df["signal"] = (
            (df["close"] > df["rolling_mean"])
            .fillna(False)
            .astype(int)
        )

        rows_processed = len(df)

        signal_rate = round(float(df["signal"].mean()), 4)

        latency = int((time.perf_counter() - start) * 1000)

        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": signal_rate,
            "latency_ms": latency,
            "seed": seed,
            "status": "success"
        }

        write_metrics(args.output, metrics)

        logging.info(metrics)
        logging.info("========== JOB SUCCESS ==========")

        print(json.dumps(metrics, indent=4))

        sys.exit(0)

    except Exception as e:

        logging.exception("Job Failed")

        metrics = {
            "version": version,
            "status": "error",
            "error_message": str(e)
        }

        write_metrics(args.output, metrics)

        print(json.dumps(metrics, indent=4))

        sys.exit(1)


if __name__ == "__main__":
    main()