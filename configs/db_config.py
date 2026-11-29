from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    db_user: str = "kaushalmehra"
    DB_PASSWORD: str 
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "customer_db"
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    @property
    def database_url(self):
        return (
            f"postgresql+psycopg://"
            f"{self.db_user}:{self.DB_PASSWORD}"
            f"@{self.db_host}:{self.db_port}"
            f"/{self.db_name}"
        )
    @property
    def postgres_conn_string(self):
        return (
            f"postgresql://"
            f"{self.db_user}:{self.DB_PASSWORD}"
            f"@{self.db_host}:{self.db_port}"
            f"/{self.db_name}"
        )

    model_config = SettingsConfigDict(

        env_file=".env",
        extra="ignore"

    )


settings = Settings()

if __name__=="__main__":
    print(settings.database_url)
