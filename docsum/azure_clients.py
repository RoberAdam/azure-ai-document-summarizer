"""Azure clients. Azure SDK imports are lazy so the rest of the code can be tested offline."""
from .config import Settings


def _credential(settings: Settings):
    from azure.identity import DefaultAzureCredential

    if settings.env == "local":
        # Local run: use `az login`, skip managed identity and environment credentials.
        return DefaultAzureCredential(
            exclude_environment_credential=True,
            exclude_managed_identity_credential=True,
        )
    # In Azure: the Container App's managed identity is picked up automatically.
    return DefaultAzureCredential()


def get_openai_client(settings: Settings):
    """Return (openai_client, deployment_name) for the model in the Foundry project."""
    if not settings.project_endpoint or not settings.model_deployment:
        raise ValueError("PROJECT_ENDPOINT and MODEL_DEPLOYMENT must be set.")
    from azure.ai.projects import AIProjectClient

    project = AIProjectClient(endpoint=settings.project_endpoint, credential=_credential(settings))
    return project.get_openai_client(api_version="2024-10-21"), settings.model_deployment


def get_document_intelligence_client(settings: Settings):
    """Key if one is configured, otherwise Entra ID (needs the 'Cognitive Services User' role)."""
    if not settings.di_endpoint:
        raise ValueError("DOCUMENTINTELLIGENCE_ENDPOINT must be set to read PDF files.")
    from azure.ai.documentintelligence import DocumentIntelligenceClient

    if settings.di_key:
        from azure.core.credentials import AzureKeyCredential

        credential = AzureKeyCredential(settings.di_key)
    else:
        credential = _credential(settings)
    return DocumentIntelligenceClient(endpoint=settings.di_endpoint, credential=credential)
