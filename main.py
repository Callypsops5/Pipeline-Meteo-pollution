# main.py à la racine
from etl.pipeline import run_etl

if __name__ == "__main__":
    # On exécute uniquement Pandas en local
    run_etl(engine="pandas")
