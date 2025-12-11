"""HiddenLayer client for threat detection and input/output control."""

from hiddenlayer import HiddenLayer
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
import logging

from app.config import Settings

# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class ThreatDetection:
    """Represents a detected threat from HiddenLayer analysis."""
    detector_name: str
    phase: str  # "input" or "output"
    detected: bool
    threat_level: str
    action_taken: str  # "block", "log", or "allow"
    findings: List[Dict[str, Any]] = field(default_factory=list)
    processing_time_ms: float = 0.0


@dataclass
class HiddenLayerResult:
    """Parsed result from HiddenLayer analysis."""
    event_id: str
    analyzed_at: str
    provider: str
    model: str
    processing_time_ms: float

    # Evaluation summary
    evaluation_action: str  # "Allow" or "Block"
    has_detections: bool
    threat_level: str  # "none", "low", "medium", "high", "critical"

    # Detections
    detections: List[ThreatDetection] = field(default_factory=list)

    # Actions taken by our policy
    should_block: bool = False
    blocked_by: Optional[str] = None

    # Original response for detailed logging
    raw_response: Dict[str, Any] = field(default_factory=dict)


class HiddenLayerClient:
    """Singleton client for HiddenLayer Interactions API."""

    _instance: Optional['HiddenLayerClient'] = None
    _client: Optional[HiddenLayer] = None
    _config: Optional[Settings] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def initialize(self, settings: Settings) -> None:
        """
        Initialize HiddenLayer client with settings.

        Args:
            settings: Application settings containing HiddenLayer configuration
        """
        if self._client is not None:
            logger.info("HiddenLayer client already initialized")
            return  # Already initialized

        self._config = settings

        if not settings.hiddenlayer_enabled:
            logger.info("HiddenLayer integration is disabled")
            return

        if not settings.hiddenlayer_client_id or not settings.hiddenlayer_client_secret:
            logger.warning("HiddenLayer credentials not provided, skipping initialization")
            return

        try:
            # Initialize HiddenLayer SDK client
            self._client = HiddenLayer(
                client_id=settings.hiddenlayer_client_id,
                client_secret=settings.hiddenlayer_client_secret,
                environment=settings.hiddenlayer_environment
            )

            logger.info(
                f"HiddenLayer client initialized successfully "
                f"(environment: {settings.hiddenlayer_environment})"
            )

        except Exception as e:
            logger.error(f"Failed to initialize HiddenLayer client: {e}")
            if not settings.hiddenlayer_fail_open:
                raise

    def _format_input_request(
        self,
        prompt: str,
        user_id: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format user input for HiddenLayer analysis.

        Args:
            prompt: User's input prompt
            user_id: User identifier
            model: Model name
            metadata: Additional metadata

        Returns:
            Formatted request dict for HiddenLayer API
        """
        request_metadata = {
            "model": model,
            "requester_id": user_id,
            "provider": "openai",
        }
        if metadata:
            request_metadata.update(metadata)

        return {
            "metadata": request_metadata,
            "input": {
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            }
        }

    def _format_output_request(
        self,
        prompt: str,
        output: str,
        user_id: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format agent output for HiddenLayer analysis.

        Args:
            prompt: Original user prompt
            output: Agent's output response
            user_id: User identifier
            model: Model name
            metadata: Additional metadata

        Returns:
            Formatted request dict for HiddenLayer API
        """
        request_metadata = {
            "model": model,
            "requester_id": user_id,
            "provider": "openai",
        }
        if metadata:
            request_metadata.update(metadata)

        return {
            "metadata": request_metadata,
            "input": {
                "messages": [
                    {"role": "user", "content": prompt}
                ]
            },
            "output": {
                "messages": [
                    {"role": "assistant", "content": output}
                ]
            }
        }

    def _parse_response(
        self,
        response: Any,  # Can be dict or Pydantic model from SDK
        phase: str
    ) -> HiddenLayerResult:
        """
        Parse HiddenLayer API response and determine actions based on evaluation.action.

        Args:
            response: API response from HiddenLayer (dict or Pydantic model)
            phase: "input" or "output"

        Returns:
            Parsed HiddenLayerResult with action determination from API
        """
        # Convert Pydantic model to dict if needed
        if hasattr(response, 'model_dump'):
            response_dict = response.model_dump()
        elif hasattr(response, 'dict'):
            response_dict = response.dict()
        elif isinstance(response, dict):
            response_dict = response
        else:
            raise TypeError(f"Unexpected response type: {type(response)}")

        metadata = response_dict.get("metadata", {})
        analysis = response_dict.get("analysis", [])
        evaluation = response_dict.get("evaluation", {})

        # Use evaluation.action from API to determine blocking
        evaluation_action = evaluation.get("action", "Allow")
        should_block = evaluation_action == "Block"

        # Parse detections for observability and logging
        detections = []
        blocked_by = None

        for detector in analysis:
            detector_name = detector.get("name", "unknown")
            detected = detector.get("detected", False)
            detector_phase = detector.get("phase", phase)

            # Only process detections for the current phase
            if detected and detector_phase == phase:
                # Determine action_taken based on evaluation.action
                # If evaluation says "Block", all detected threats contributed
                # If evaluation says "Alert", threats were detected but not blocking
                action_taken = "block" if should_block else "alert"

                detection = ThreatDetection(
                    detector_name=detector_name,
                    phase=phase,
                    detected=True,
                    threat_level=evaluation.get("threat_level", "unknown"),
                    action_taken=action_taken,
                    findings=detector.get("findings", {}),
                    processing_time_ms=detector.get("processing_time_ms", 0.0)
                )
                detections.append(detection)

                # Track the first blocking detector for error messages
                if should_block and blocked_by is None:
                    blocked_by = detector_name

        return HiddenLayerResult(
            event_id=metadata.get("event_id", "unknown"),
            analyzed_at=metadata.get("analyzed_at", ""),
            provider=metadata.get("provider", ""),
            model=metadata.get("model", ""),
            processing_time_ms=metadata.get("processing_time_ms", 0.0),
            evaluation_action=evaluation_action,
            has_detections=evaluation.get("has_detections", False),
            threat_level=evaluation.get("threat_level", "none"),
            detections=detections,
            should_block=should_block,
            blocked_by=blocked_by,
            raw_response=response_dict
        )

    async def analyze_input(
        self,
        prompt: str,
        user_id: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[HiddenLayerResult]:
        """
        Analyze user input for threats.

        Args:
            prompt: User's input prompt
            user_id: User identifier
            model: Model name
            metadata: Additional metadata

        Returns:
            HiddenLayerResult if analysis performed, None if disabled or error with fail_open
        """
        if not self._config or not self._config.hiddenlayer_enabled:
            return None

        if not self._config.hiddenlayer_analyze_input:
            return None

        if not self._client:
            logger.warning("HiddenLayer client not initialized, skipping input analysis")
            return None

        try:
            # Format request
            request_data = self._format_input_request(prompt, user_id, model, metadata)

            logger.info(f"Analyzing input for user {user_id}")

            # Call HiddenLayer API
            response = self._client.interactions.analyze(**request_data)

            # Parse response
            result = self._parse_response(response, phase="input")

            logger.info(
                f"Input analysis complete: event_id={result.event_id}, "
                f"threat_level={result.threat_level}, should_block={result.should_block}"
            )

            return result

        except Exception as e:
            logger.error(f"Error analyzing input: {e}", exc_info=True)

            # Handle based on fail_open setting
            if self._config.hiddenlayer_fail_open:
                logger.warning("Allowing request due to fail_open=True")
                return None
            else:
                # Re-raise to block request
                raise

    async def analyze_output(
        self,
        prompt: str,
        output: str,
        user_id: str,
        model: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[HiddenLayerResult]:
        """
        Analyze agent output for threats.

        Args:
            prompt: Original user prompt
            output: Agent's output response
            user_id: User identifier
            model: Model name
            metadata: Additional metadata

        Returns:
            HiddenLayerResult if analysis performed, None if disabled or error with fail_open
        """
        if not self._config or not self._config.hiddenlayer_enabled:
            return None

        if not self._config.hiddenlayer_analyze_output:
            return None

        if not self._client:
            logger.warning("HiddenLayer client not initialized, skipping output analysis")
            return None

        try:
            # Format request
            request_data = self._format_output_request(prompt, output, user_id, model, metadata)

            logger.info(f"Analyzing output for user {user_id}")

            # Call HiddenLayer API
            response = self._client.interactions.analyze(**request_data)

            # Parse response
            result = self._parse_response(response, phase="output")

            logger.info(
                f"Output analysis complete: event_id={result.event_id}, "
                f"threat_level={result.threat_level}, should_block={result.should_block}"
            )

            return result

        except Exception as e:
            logger.error(f"Error analyzing output: {e}", exc_info=True)

            # Handle based on fail_open setting
            if self._config.hiddenlayer_fail_open:
                logger.warning("Allowing response due to fail_open=True")
                return None
            else:
                # Re-raise to block response
                raise

    def create_summary(self, result: Optional[HiddenLayerResult]) -> Dict[str, Any]:
        """
        Create a summary dict for API response metadata.

        Args:
            result: HiddenLayerResult from analysis

        Returns:
            Summary dict for inclusion in API response
        """
        if not result:
            return {"analyzed": False}

        return {
            "analyzed": True,
            "event_id": result.event_id,
            "threat_level": result.threat_level,
            "has_detections": result.has_detections,
            "should_block": result.should_block,
            "blocked_by": result.blocked_by,
            "detections_count": len(result.detections),
            "detector_summary": [
                {
                    "name": d.detector_name,
                    "action": d.action_taken
                }
                for d in result.detections
            ]
        }

    def create_langfuse_metadata(self, result: Optional[HiddenLayerResult]) -> Dict[str, Any]:
        """
        Create detailed metadata for Langfuse trace.

        Args:
            result: HiddenLayerResult from analysis

        Returns:
            Detailed metadata dict for Langfuse trace enrichment
        """
        if not result:
            return {"hiddenlayer_analyzed": False}

        return {
            "hiddenlayer_event_id": result.event_id,
            "hiddenlayer_analyzed_at": result.analyzed_at,
            "hiddenlayer_threat_level": result.threat_level,
            "hiddenlayer_has_detections": result.has_detections,
            "hiddenlayer_evaluation_action": result.evaluation_action,
            "hiddenlayer_should_block": result.should_block,
            "hiddenlayer_blocked_by": result.blocked_by,
            "hiddenlayer_processing_ms": result.processing_time_ms,
            "hiddenlayer_detections": [
                {
                    "detector": d.detector_name,
                    "phase": d.phase,
                    "threat_level": d.threat_level,
                    "action_taken": d.action_taken,
                    "findings": d.findings
                }
                for d in result.detections
            ],
            # Include full raw response for deep inspection in Langfuse
            "hiddenlayer_raw_response": result.raw_response
        }


# Singleton instance
hiddenlayer_client = HiddenLayerClient()
