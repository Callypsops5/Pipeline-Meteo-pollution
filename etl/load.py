from sqlalchemy import create_engine
import pandas as pd

def load_to_postgres(df: pd.DataFrame, table_name: str, db_url: str):
    """
    Charge les données dans PostgreSQL.
    """
    engine = create_engine(db_url)
    df.to_sql(table_name, engine, if_exists="replace", index=False)
