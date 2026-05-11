"""
OpenAI LLM Provider for LangChain integration.

This module provides a centralized way to manage OpenAI LLM and embedding services
using LangChain's ChatOpenAI and OpenAIEmbeddings with custom NTT Data endpoint.
"""

import os
import logging
from typing import Optional, Dict, Any
from dotenv import load_dotenv

# LangChain imports
import httpx
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

# Configure logging
logger = logging.getLogger(__name__)


class OpenAILLMProvider:
    """
    Provider for OpenAI LLM and embedding services using LangChain.

    This class manages authentication and configuration for custom OpenAI-compatible
    services used in the application.
    """

    def __init__(
        self,
        bearer_token: Optional[str] = None,
        asset_id: Optional[str] = None,
        llm_model: Optional[str] = None,
        embedding_model: Optional[str] = None,
        project_id: Optional[str] = None,
    ):
        """
        Initialize the OpenAI LLM Provider.

        Args:
            bearer_token: Bearer token for Authorization header (required per request)
            asset_id: Asset ID for axet-asset-id header (required per request)
            base_url: API base URL without /responses endpoint (defaults to env var OPENAI_BASE_URL)
            llm_model: LLM model name (defaults to env var OPENAI_LLM_MODEL)
            embedding_model: Embedding model name (defaults to env var OPENAI_EMBEDDING_MODEL)
            project_id: Project ID for URL construction (defaults to env var PROJECT_ID)
        """
        # Load environment variables
        load_dotenv()

        # Store request-specific headers (can be None initially)
        self.bearer_token = bearer_token
        self.asset_id = asset_id
        
        # Initialize configuration from env
        self.project_id = project_id or os.getenv("PROJECT_ID")
        self.llm_model = llm_model
        self.embedding_model = embedding_model or os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
        
        # Construct base URL
        self.base_url = f"https://axet.nttdata.com/api/llm-enabler/v2/openai/ntt/{self.project_id}/v1"

        # Validate static configuration only
        self._validate_configuration()

        logger.info("OpenAI LLM Provider initialized successfully")

    # -------------------------------------------------------------------------
    # Validation
    # -------------------------------------------------------------------------

    def _validate_configuration(self) -> None:
        """
        Validate that static configuration values are present.

        Raises:
            ValueError: If any required configuration is missing
        """
        required_configs = {
            "PROJECT_ID": self.project_id,
            "OPENAI_LLM_MODEL": self.llm_model,
        }

        missing = [k for k, v in required_configs.items() if not v]
        if missing:
            error_msg = f"Missing required environment variables: {', '.join(missing)}"
            logger.error(error_msg)
            raise ValueError(error_msg)

    def _validate_request_headers(self) -> None:
        """
        Validate that request-specific headers are present.

        Raises:
            ValueError: If required headers are missing
        """
        if not self.bearer_token:
            raise ValueError("Bearer token is required. Pass it when creating the provider or call set_headers().")
        if not self.asset_id:
            raise ValueError("Asset ID is required. Pass it when creating the provider or call set_headers().")

    # -------------------------------------------------------------------------
    # Header Management
    # -------------------------------------------------------------------------

    def set_headers(self, bearer_token: str, asset_id: str) -> None:
        """
        Set the request headers for this provider instance.

        Args:
            bearer_token: Bearer token for Authorization header
            asset_id: Asset ID for axet-asset-id header
        """
        self.bearer_token = bearer_token
        self.asset_id = asset_id
        logger.debug("Request headers updated")

    # -------------------------------------------------------------------------
    # LLM Management
    # -------------------------------------------------------------------------

    def get_llm(self, temperature: float = 0, **kwargs) -> ChatOpenAI:
        """
        Get or create the ChatOpenAI LLM instance.

        Args:
            temperature: Temperature for generation (default: 0)
            **kwargs: Additional arguments to pass to ChatOpenAI

        Returns:
            Configured ChatOpenAI instance.

        Raises:
            ValueError: If required headers are not set
        """
        # Validate headers before creating LLM
        self._validate_request_headers()
        
        logger.info("Creating ChatOpenAI LLM instance...")
        
        # Prepare default headers - these will be sent with every request
        default_headers = {
            "Authorization": f"Bearer {self.bearer_token}",
            "axet-asset-id": self.asset_id,
            "Content-Type": "application/json",
        }
        
        # Create HTTP client that doesn't verify SSL
        http_client = httpx.Client(verify=False)
        
        llm = ChatOpenAI(
            model=self.llm_model,
            openai_api_key="dummy-key",  # Required by LangChain but not used
            openai_api_base=self.base_url,
            default_headers=default_headers,
            temperature=temperature,
            http_client=http_client,
            **kwargs
        )
        logger.info(f"ChatOpenAI LLM instance created. Base URL: {self.base_url}")

        return llm

    # -------------------------------------------------------------------------
    # Embeddings Management
    # -------------------------------------------------------------------------

    def get_embedder(self) -> OpenAIEmbeddings:
        """
        Create an OpenAIEmbeddings instance.

        Returns:
            Configured OpenAIEmbeddings instance.

        Raises:
            ValueError: If required headers are not set
        """
        try:
            # Validate headers before creating embedder
            self._validate_request_headers()
            
            logger.info("Creating OpenAIEmbeddings instance...")
            
            # Prepare default headers
            default_headers = {
                "Authorization": f"Bearer {self.bearer_token}",
                "axet-asset-id": self.asset_id,
                "Content-Type": "application/json",
            }

            embedder = OpenAIEmbeddings(
                model=self.embedding_model,
                openai_api_key="dummy-key",  # Required by LangChain but not used
                openai_api_base=self.base_url,
                default_headers=default_headers,
            )

            logger.info("OpenAIEmbeddings instance created successfully.")
            return embedder

        except ImportError:
            logger.error(
                "langchain_openai not installed. Install with: pip install langchain-openai"
            )
            raise
        except Exception as e:
            logger.error(f"Error creating embedder: {e}")
            raise

    # -------------------------------------------------------------------------
    # Config helpers for external use
    # -------------------------------------------------------------------------

    def get_llm_config(self) -> Dict[str, Any]:
        """
        Return LLM configuration dictionary for external tools.

        Returns:
            Dict containing LangChain LLM reference and metadata.
        """
        llm = self.get_llm()
        config = {
            "provider": "custom",
            "config": {
                "llm": llm,
                "model_name": self.llm_model,
                "openai_api_base": self.base_url,
            },
        }
        logger.info("LLM configuration for LangChain prepared successfully.")
        return config

    def get_embedder_config(self) -> Dict[str, Any]:
        """
        Return embedder configuration dictionary for external tools.

        Returns:
            Dict containing LangChain embedder reference and metadata.
        """
        embedder = self.get_embedder()
        config = {
            "provider": "custom",
            "config": {
                "embedder": embedder,
                "model_name": self.embedding_model,
                "openai_api_base": self.base_url,
            },
        }
        logger.info("Embedder configuration for LangChain prepared successfully.")
        return config

    # -------------------------------------------------------------------------
    # Diagnostics
    # -------------------------------------------------------------------------

    def test_connection(self) -> bool:
        """
        Test connection to OpenAI services.

        Returns:
            True if successful, False otherwise.
        """
        try:
            if not self.bearer_token or not self.asset_id:
                logger.error("Bearer token or asset ID is missing.")
                return False

            llm = self.get_llm()
            if not llm:
                logger.error("LLM initialization failed.")
                return False

            # Simple test invocation
            logger.info("Testing connection with simple query...")
            response = llm.invoke("Hello")
            print(f"Connection test response: {response.content[:50]}...")
            logger.info(f"Connection test response: {response.content[:50]}...")

            logger.info("OpenAI connection test successful.")
            return True
        except Exception as e:
            logger.error(f"OpenAI connection test failed: {e}")
            return False
