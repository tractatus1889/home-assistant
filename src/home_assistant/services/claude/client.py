"""
Claude API client for AI-powered email analysis.

This module provides a client for the Anthropic Claude API, enabling
intelligent extraction of structured information from unstructured text.
"""

import json
from typing import Optional, Type, TypeVar, List

from anthropic import Anthropic, AnthropicError
from pydantic import BaseModel, ValidationError

from home_assistant.config.settings import settings
from home_assistant.core.exceptions import ClaudeAPIError, ValidationError as AppValidationError
from home_assistant.services.claude.extractors import (
    EXTRACTION_PROMPTS,
    EXTRACTION_SCHEMAS,
)
from home_assistant.utils.logger import get_logger

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


class ClaudeClient:
    """
    Client for interacting with Claude API.

    Provides methods for extracting structured data from text using AI.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """
        Initialize Claude client.

        Args:
            api_key: Anthropic API key (uses settings if not provided)
            model: Claude model to use (uses settings if not provided)

        Raises:
            ClaudeAPIError: If API key is missing
        """
        self.api_key = api_key or settings.CLAUDE_API_KEY
        if not self.api_key:
            raise ClaudeAPIError(
                "Claude API key not found. Please set HA_CLAUDE_API_KEY environment variable."
            )

        self.model = model or settings.CLAUDE_MODEL
        self.client = Anthropic(api_key=self.api_key)

        logger.info(f"Initialized Claude client with model: {self.model}")

    def extract_structured_data(
        self,
        text: str,
        schema: Type[T],
        prompt_template: str,
        max_tokens: int = 1024,
    ) -> T:
        """
        Extract structured data from text using Claude.

        Args:
            text: Text to extract data from (email content, etc.)
            schema: Pydantic model class defining the expected structure
            prompt_template: Prompt template with {email_content} placeholder
            max_tokens: Maximum tokens for Claude response

        Returns:
            Instance of the schema with extracted data

        Raises:
            ClaudeAPIError: If API request fails
            AppValidationError: If response doesn't match schema
        """
        try:
            # Format prompt with email content
            # Use replace() instead of format() to avoid issues with curly braces in email content
            prompt = prompt_template.replace("{email_content}", text)

            logger.debug(f"Sending request to Claude API (model: {self.model})")

            # Call Claude API
            response = self.client.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )

            # Extract text from response
            response_text = response.content[0].text.strip()

            logger.debug(f"Received response from Claude: {response_text[:200]}...")

            # Parse JSON response
            try:
                data = json.loads(response_text)
            except json.JSONDecodeError as e:
                # Try to extract JSON from markdown code block if present
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    response_text = response_text[json_start:json_end].strip()
                    data = json.loads(response_text)
                else:
                    logger.error(f"Failed to parse JSON: {response_text}")
                    raise ClaudeAPIError(f"Invalid JSON response from Claude: {e}") from e

            # Validate against Pydantic schema
            result = schema(**data)
            logger.info(f"Successfully extracted {schema.__name__}")

            return result

        except AnthropicError as e:
            logger.error(f"Claude API error: {e}")
            raise ClaudeAPIError(f"Claude API request failed: {e}") from e
        except ValidationError as e:
            logger.error(f"Schema validation error: {e}")
            raise AppValidationError(f"Response doesn't match expected schema: {e}") from e

    def extract_from_email(
        self,
        email_content: str,
        extraction_type: str,
    ) -> BaseModel:
        """
        Extract structured information from an email.

        Args:
            email_content: Email body text
            extraction_type: Type of extraction (shipping, billing, meeting, etc.)

        Returns:
            Pydantic model with extracted data

        Raises:
            ClaudeAPIError: If extraction type is invalid or API fails
        """
        if extraction_type not in EXTRACTION_SCHEMAS:
            valid_types = ", ".join(EXTRACTION_SCHEMAS.keys())
            raise ClaudeAPIError(
                f"Invalid extraction type: {extraction_type}. "
                f"Valid types: {valid_types}"
            )

        schema = EXTRACTION_SCHEMAS[extraction_type]
        prompt = EXTRACTION_PROMPTS[extraction_type]

        logger.info(f"Extracting {extraction_type} information from email")

        return self.extract_structured_data(
            text=email_content,
            schema=schema,
            prompt_template=prompt,
        )

    def batch_extract(
        self,
        texts: List[str],
        extraction_type: str,
    ) -> List[BaseModel]:
        """
        Extract structured information from multiple texts.

        Args:
            texts: List of text contents (emails, etc.)
            extraction_type: Type of extraction to perform

        Returns:
            List of extracted data models

        Note:
            This processes texts sequentially. For high volume, consider
            implementing async batch processing.
        """
        results = []

        logger.info(f"Batch extracting {extraction_type} from {len(texts)} texts")

        for i, text in enumerate(texts, 1):
            try:
                result = self.extract_from_email(text, extraction_type)
                results.append(result)
                logger.debug(f"Processed {i}/{len(texts)}")
            except Exception as e:
                logger.warning(f"Failed to extract from text {i}: {e}")
                # Continue processing remaining texts
                continue

        logger.info(f"Successfully extracted {len(results)}/{len(texts)} items")

        return results

    def summarize_email(self, email_content: str) -> BaseModel:
        """
        Generate a summary of an email.

        Args:
            email_content: Email body text

        Returns:
            EmailSummary model with summary and metadata
        """
        return self.extract_from_email(email_content, "summary")

    def analyze_for_tracking(self, email_content: str) -> BaseModel:
        """
        Extract shipping/tracking information from an email.

        Args:
            email_content: Email body text

        Returns:
            TrackingInfo model
        """
        return self.extract_from_email(email_content, "shipping")

    def analyze_for_billing(self, email_content: str) -> BaseModel:
        """
        Extract billing information from an email.

        Args:
            email_content: Email body text

        Returns:
            BillingInfo model
        """
        return self.extract_from_email(email_content, "billing")

    def analyze_for_meetings(self, email_content: str) -> BaseModel:
        """
        Extract meeting details from an email.

        Args:
            email_content: Email body text

        Returns:
            MeetingInfo model
        """
        return self.extract_from_email(email_content, "meeting")

    def extract_action_items(self, email_content: str) -> BaseModel:
        """
        Extract action items from an email.

        Args:
            email_content: Email body text

        Returns:
            ActionItems model
        """
        return self.extract_from_email(email_content, "action_items")

    def analyze_for_flights(self, email_content: str) -> BaseModel:
        """
        Extract flight information from an email.

        Args:
            email_content: Email body text

        Returns:
            FlightInfo model
        """
        return self.extract_from_email(email_content, "flight")

    def analyze_for_hotels(self, email_content: str) -> BaseModel:
        """
        Extract hotel reservation information from an email.

        Args:
            email_content: Email body text

        Returns:
            HotelInfo model
        """
        return self.extract_from_email(email_content, "hotel")
