from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Banco
    database_url: str

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # JWT
    secret_key: str = "dev-secret-troque-em-producao"
    access_token_expire_minutes: int = 1440

    # E-mail
    resend_api_key: str = ""
    email_from: str = "noreply@licensehub.com"
    email_from_name: str = "LicenseHub"

    # WhatsApp Z-API
    zapi_instance: str = ""
    zapi_token: str = ""

    # Pagamento
    pix_chave: str = ""
    pix_beneficiario: str = "LicenseHub"
    boleto_instrucoes: str = "Pagar até o vencimento."

    # Preços
    preco_mensal: float = 190.0
    preco_anual: float = 1900.0

    # Ambiente
    environment: str = "development"

    class Config:
        env_file = ".env"


@lru_cache
def get_settings() -> Settings:
    return Settings()
