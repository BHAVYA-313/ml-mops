# MLOps Technical Assessment

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run Locally

```bash
python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log
```

## Docker Build

```bash
docker build -t mlops-task .
```

## Docker Run

```bash
docker run --rm mlops-task
```

The program generates:

- metrics.json
- run.log

and prints metrics.json to the terminal.