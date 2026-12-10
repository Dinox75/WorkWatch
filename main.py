import argparse
import importlib
import json
import math
from pathlib import Path
import sys
import threading
import time


CONFIG_PADRAO = Path(__file__).resolve().parent / "config" / "config.json"
MONITORES = {
    "window_tracker": "iniciar_monitoramento",
    "presence_detector": "monitorar_presenca",
    "idle_tracker": "monitorar_inatividade",
    "multitask_analyzer": "monitorar_multitarefa",
}


def carregar_config(caminho):
    with caminho.open(encoding="utf-8") as arquivo:
        config = json.load(arquivo)
    if not isinstance(config, dict):
        raise ValueError("A configuração deve ser um objeto JSON.")
    for nome in MONITORES:
        parametros = config.get(nome)
        if not isinstance(parametros, dict):
            raise ValueError(f"{nome}: seção obrigatória.")
        if not isinstance(parametros.get("enabled"), bool):
            raise ValueError(f"{nome}.enabled: use true ou false.")
        intervalo = parametros.get("interval_seconds")
        valido = type(intervalo) is int and intervalo > 0
        if isinstance(intervalo, float):
            valido = math.isfinite(intervalo) and intervalo > 0
        if parametros["enabled"] and not valido:
            raise ValueError(f"{nome}.interval_seconds: use um número positivo finito.")
    return config


def main(argv=None):
    parser = argparse.ArgumentParser(description="Monitoramento local do WorkWatch.")
    parser.add_argument(
        "--validar-config", nargs="?", const=CONFIG_PADRAO, type=Path, metavar="ARQUIVO",
        help="confere o JSON e lista os módulos ativos, sem iniciar monitoramento",
    )
    args = parser.parse_args(argv)
    try:
        config = carregar_config(args.validar_config or CONFIG_PADRAO)
    except (OSError, ValueError) as erro:
        print(f"Configuração inválida: {erro}", file=sys.stderr)
        return 2

    ativos = [nome for nome in MONITORES if config[nome]["enabled"]]
    if args.validar_config is not None:
        print("Configuração válida. Módulos ativos: " + (", ".join(ativos) or "nenhum") + ".")
        return 0
    if not ativos:
        print("Nenhum módulo ativo. Monitoramento não iniciado.")
        return 0

    stop_event = threading.Event()
    try:
        funcoes = {nome: getattr(importlib.import_module(f"monitor.{nome}"), MONITORES[nome])
                   for nome in ativos}
    except ImportError as erro:
        print(f"Não foi possível carregar um monitor: {erro}", file=sys.stderr)
        return 1

    threads = []
    try:
        for nome, funcao in funcoes.items():
            thread = threading.Thread(target=funcao, name=nome,
                                      args=(stop_event, config[nome]["interval_seconds"]))
            thread.start()
            threads.append(thread)
        print("WorkWatch rodando ... Pressione Ctrl+C para parar.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nParando WorkWatch...")
    finally:
        stop_event.set()
        for thread in threads:
            thread.join()
    print("WorkWatch parado com sucesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
