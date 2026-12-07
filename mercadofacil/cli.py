import argparse
import importlib
import sys

STAGES = ["wordcount", "stream", "nosql", "rdd", "sql", "ml", "nlp", "dw", "viz", "pipeline", "api"]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    p = argparse.ArgumentParser(prog="run.sh")
    p.add_argument("stage")
    p.add_argument("--input", required=True)
    p.add_argument("--output")
    p.add_argument("--port", type=int, default=8000)
    try:
        args = p.parse_args(argv)
    except SystemExit as e:
        return int(e.code) if e.code else 2
    if args.stage not in STAGES:
        print(f"erro: estágio desconhecido '{args.stage}'. Válidos: {', '.join(STAGES)}", file=sys.stderr)
        return 2
    try:
        mod = importlib.import_module(f"mercadofacil.stages.{args.stage}")
        if args.stage == "api":
            mod.run(args.input, args.port)
        else:
            if not args.output:
                print("erro: --output é obrigatório", file=sys.stderr)
                return 2
            mod.run(args.input, args.output)
    except KeyboardInterrupt:
        return 0
    except Exception as e:  # qualquer falha => código != 0
        print(f"erro no estágio {args.stage}: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    return 0
