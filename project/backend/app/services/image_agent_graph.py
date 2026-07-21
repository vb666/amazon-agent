"""LangGraph orchestration for ecommerce product image generation.

The graph owns request normalization, prompt planning, parallel generation,
deterministic image validation, and targeted retries. The image provider owns
the external API call and must expose an async ``generate_image`` method.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, TypedDict

from langgraph.graph import END, StateGraph
from loguru import logger


IMAGE_TYPES = ("main", "scene", "info", "size", "a_plus")
DEFAULT_IMAGE_TYPES = ("main", "scene", "info")
_SAFE_NEGATIVE_PROMPT = (
    "blurry, low quality, distorted product, extra objects, unreadable text, "
    "watermark, logo"
)
_MODULE_DIMENSIONS = {
    "main": (2000, 2000),
    "scene": (1500, 1000),
    "info": (1200, 1200),
    "size": (1200, 1200),
    "a_plus": (970, 600),
}


class ImageAgentState(TypedDict, total=False):
    """State passed between orchestration nodes."""

    request: Dict[str, Any]
    normalized: Dict[str, Any]
    plans: List[Dict[str, Any]]
    results: Dict[str, Dict[str, Any]]
    quality: Dict[str, Any]
    attempts: Dict[str, int]
    retry_types: List[str]
    status: str
    steps: List[str]
    trace: List[Dict[str, Any]]
    error: Optional[str]


def _clean(value: Any, *, default: str = "", limit: int = 500) -> str:
    """Normalize user supplied text before it is inserted into prompts."""
    if value is None:
        return default
    value = re.sub(r"\s+", " ", str(value)).strip()
    return value[:limit]


def _clean_features(value: Any) -> List[str]:
    if not isinstance(value, (list, tuple)):
        return []
    cleaned = [_clean(item, limit=120) for item in value]
    return [item for item in cleaned if item][:8]


def normalize_request(state: ImageAgentState) -> ImageAgentState:
    """Validate and fill defaults without making an external call."""
    request = state.get("request") or {}
    product_name = _clean(request.get("product_name"))
    product_type = _clean(request.get("product_type"))
    if not product_name or not product_type:
        raise ValueError("product_name and product_type are required")

    requested_types = request.get("image_types", request.get("types", DEFAULT_IMAGE_TYPES))
    if isinstance(requested_types, str):
        requested_types = requested_types.split(",")
    if not isinstance(requested_types, (list, tuple)) or not requested_types:
        raise ValueError("image_types must contain at least one supported type")

    cleaned_types = [_clean(image_type).lower() for image_type in requested_types]
    if not all(cleaned_types):
        raise ValueError("image_types must not contain empty values")
    unsupported = [image_type for image_type in cleaned_types if image_type not in IMAGE_TYPES]
    if unsupported:
        raise ValueError(f"unsupported image_types: {', '.join(dict.fromkeys(unsupported))}")
    image_types = list(dict.fromkeys(cleaned_types))

    raw_counts = request.get("counts") or {}
    if not isinstance(raw_counts, Mapping):
        raise ValueError("counts must be an object keyed by image type")
    max_retries = max(0, min(int(request.get("max_retries", 1)), 3))
    normalized = {
        "product_name": product_name,
        "product_type": product_type,
        "image_types": image_types,
        "color": _clean(request.get("color"), default="white", limit=80) or "white",
        "style": _clean(request.get("style"), default="modern", limit=80) or "modern",
        "scene": _clean(request.get("scene"), default="home", limit=100) or "home",
        "marketplace": _clean(request.get("marketplace"), default="amazon_us", limit=50)
        or "amazon_us",
        "language": _clean(request.get("language"), default="en", limit=20) or "en",
        "product_brief": _clean(request.get("product_brief"), limit=1000),
        "negative_prompt": _clean(request.get("negative_prompt"), limit=500)
        or _SAFE_NEGATIVE_PROMPT,
        "features": _clean_features(request.get("features"))
        or ["Premium quality", "Modern design", "Easy to use"],
        "counts": {
            image_type: max(1, min(int(raw_counts.get(image_type, 1)), 4))
            for image_type in image_types
        },
        "max_retries": max_retries,
    }
    return {
        **state,
        "normalized": normalized,
        "steps": [*state.get("steps", []), "normalize"],
        "trace": [
            *state.get("trace", []),
            {
                "node": "normalize",
                "status": "success",
                "message": f"normalized {len(image_types)} requested modules",
            },
        ],
    }


def compose_plans(state: ImageAgentState) -> ImageAgentState:
    """Create channel-specific ecommerce prompts from normalized product data."""
    data = state["normalized"]
    name = data["product_name"]
    product_type = data["product_type"]
    style = data["style"]
    color = data["color"]
    features = ", ".join(data["features"])
    scene = data["scene"]
    marketplace = data["marketplace"]
    language = data["language"]
    brief = data["product_brief"]

    prompts = {
        "main": (
            f"Professional ecommerce product photography of {name} ({product_type}), "
            f"{color} product, pure white background, centered, product fills about 85% "
            f"of frame, studio lighting, sharp details, target marketplace {marketplace}, "
            f"output language {language}, no text, no watermark, no logo."
        ),
        "scene": (
            f"Lifestyle ecommerce photography of {name} ({product_type}) in a {style} "
            f"{scene} setting, natural light, product clearly visible and in use, "
            f"realistic premium composition for {marketplace}, output language {language}, "
            "no text, no watermark, no logo."
        ),
        "info": (
            f"Clean ecommerce product infographic for {name} ({product_type}), "
            f"highlighting {features}, {style} visual hierarchy, legible concise labels, "
            f"white background, target marketplace {marketplace}, output language {language}, "
            "no watermark, no logo, no unrelated branding."
        ),
        "size": (
            f"Ecommerce product dimension reference for {name} ({product_type}), "
            "clear product silhouette with accurate-looking measurement guides, "
            f"minimal white background, target marketplace {marketplace}, no watermark, no logo."
        ),
        "a_plus": (
            f"Amazon A+ ecommerce banner featuring {name} ({product_type}), {style} "
            f"brand-safe composition, benefits {features}, product remains the focus, "
            f"clean space for catalog copy, target marketplace {marketplace}, output language {language}, "
            "no watermark, no logo, no unrelated branding."
        ),
    }
    brief_suffix = f" Product brief: {brief}." if brief else ""
    plans = []
    for image_type in data["image_types"]:
        width, height = _MODULE_DIMENSIONS[image_type]
        plans.append(
            {
                "type": image_type,
                "prompt": f"{prompts[image_type]}{brief_suffix}",
                "width": width,
                "height": height,
                "count": data["counts"].get(image_type, 1),
            }
        )
    return {
        **state,
        "plans": plans,
        "retry_types": list(data["image_types"]),
        "steps": [*state.get("steps", []), "compose"],
        "trace": [
            *state.get("trace", []),
            {
                "node": "compose",
                "status": "success",
                "message": f"composed {len(plans)} module plans",
            },
        ],
    }


class ImageAgentGraph:
    """Run the ecommerce image suite with an injectable image provider."""

    def __init__(self, provider: Any = None):
        if provider is None:
            from app.services.image_gen_service import image_gen_service

            provider = image_gen_service
        self.provider = provider
        self._graph = self._build_langgraph()

    def _build_langgraph(self):
        graph = StateGraph(ImageAgentState)
        graph.add_node("normalize", normalize_request)
        graph.add_node("compose", compose_plans)
        graph.add_node("generate", self._generate_node)
        graph.add_node("validate", self._validate_node)
        graph.add_node("finalize", self._finalize_node)
        graph.set_entry_point("normalize")
        graph.add_edge("normalize", "compose")
        graph.add_edge("compose", "generate")
        graph.add_edge("generate", "validate")
        graph.add_conditional_edges(
            "validate",
            self._route_after_validation,
            {"retry": "generate", "finalize": "finalize"},
        )
        graph.add_edge("finalize", END)
        return graph.compile()

    async def run(self, request: Mapping[str, Any]) -> Dict[str, Any]:
        """Execute the graph and return a JSON-serializable result."""
        state: ImageAgentState = {
            "request": dict(request),
            "steps": [],
            "trace": [],
            "attempts": {},
            "retry_types": [],
            "results": {},
        }
        state = await self._graph.ainvoke(state)
        results = state.get("results", {})
        return {
            "status": state.get("status", "failed"),
            "images": results,
            "count": sum(
                len(item.get("images", []))
                for item in results.values()
                if item.get("status") == "success"
            ),
            "module_count": len(results),
            "plans": state.get("plans", []),
            "quality": state.get("quality", {"passed": False, "issues": [], "warnings": []}),
            "steps": state.get("steps", []),
            "trace": state.get("trace", []),
            "error": state.get("error"),
            "engine": "langgraph",
        }

    async def _generate_one(
        self,
        plan: Dict[str, Any],
        data: Dict[str, Any],
        attempt: int,
    ) -> Dict[str, Any]:
        image_type = plan["type"]
        try:
            method = getattr(self.provider, "generate_image", None)
            if not callable(method):
                raise ValueError("image provider must expose generate_image")
            value = await method(
                prompt=plan["prompt"],
                negative_prompt=data["negative_prompt"],
                width=plan["width"],
                height=plan["height"],
                num_images=plan["count"],
            )
            values = value if isinstance(value, list) else [value]
            values = [item for item in values if item]
            return {
                "type": image_type,
                "status": "success",
                "image_path": values[0] if values else "",
                "images": values,
                "prompt": plan["prompt"],
                "width": plan["width"],
                "height": plan["height"],
                "requested_count": plan["count"],
                "attempts": attempt,
            }
        except Exception as exc:
            logger.warning("image agent {} attempt {} failed: {}", image_type, attempt, exc)
            return {
                "type": image_type,
                "status": "failed",
                "image_path": "",
                "images": [],
                "prompt": plan["prompt"],
                "width": plan["width"],
                "height": plan["height"],
                "requested_count": plan["count"],
                "attempts": attempt,
                "error": str(exc),
            }

    async def _generate_node(self, state: ImageAgentState) -> ImageAgentState:
        retry_types = state.get("retry_types", [])
        plans_by_type = {plan["type"]: plan for plan in state.get("plans", [])}
        attempts = dict(state.get("attempts", {}))
        selected_plans = [plans_by_type[image_type] for image_type in retry_types]
        for plan in selected_plans:
            image_type = plan["type"]
            attempts[image_type] = attempts.get(image_type, 0) + 1

        generated = await asyncio.gather(
            *(
                self._generate_one(plan, state["normalized"], attempts[plan["type"]])
                for plan in selected_plans
            )
        )
        results = dict(state.get("results", {}))
        results.update({item["type"]: item for item in generated})
        trace_events = [
            {
                "node": "generate",
                "type": item["type"],
                "attempt": item["attempts"],
                "status": item["status"],
                "message": (
                    f"provider returned {len(item.get('images', []))} images"
                    if item["status"] == "success"
                    else item.get("error", "generation failed")
                ),
            }
            for item in generated
        ]
        return {
            **state,
            "attempts": attempts,
            "results": results,
            "retry_types": [],
            "steps": [*state.get("steps", []), "generate"],
            "trace": [*state.get("trace", []), *trace_events],
        }

    def _validate_node(self, state: ImageAgentState) -> ImageAgentState:
        issues: List[Dict[str, str]] = []
        warnings: List[Dict[str, str]] = []
        retry_types: List[str] = []
        results: Dict[str, Dict[str, Any]] = {}
        trace_events: List[Dict[str, Any]] = []
        max_retries = state["normalized"]["max_retries"]

        for image_type, source_result in state.get("results", {}).items():
            result = dict(source_result)
            module_issues: List[Dict[str, str]] = []
            if result.get("status") != "success":
                module_issues.append(
                    self._issue(image_type, "generation_failed", result.get("error", "generation failed"))
                )
            else:
                images = result.get("images", [])
                requested_count = result.get("requested_count", 1)
                if len(images) != requested_count:
                    module_issues.append(
                        self._issue(
                            image_type,
                            "count_mismatch",
                            f"provider returned {len(images)} of {requested_count} requested images",
                        )
                    )
                for image_path in images:
                    module_issues.extend(self._validate_image(image_type, image_path, result))

            result["validation"] = {
                "passed": not module_issues,
                "issues": module_issues,
            }
            result["status"] = "success" if not module_issues else "failed"
            if module_issues:
                self._remove_invalid_images(result)
                result["images"] = []
                result["image_path"] = ""
                result["error"] = module_issues[0]["message"]
                if state.get("attempts", {}).get(image_type, 0) <= max_retries:
                    retry_types.append(image_type)
            else:
                result.pop("error", None)
            issues.extend(module_issues)
            results[image_type] = result
            trace_events.append(
                {
                    "node": "validate",
                    "type": image_type,
                    "attempt": state.get("attempts", {}).get(image_type, 0),
                    "status": "success" if not module_issues else "failed",
                    "message": (
                        "validation passed"
                        if not module_issues
                        else module_issues[0]["message"]
                    ),
                    "issues": module_issues,
                    "will_retry": image_type in retry_types,
                }
            )

        quality = {"passed": not issues, "issues": issues, "warnings": warnings}
        return {
            **state,
            "results": results,
            "quality": quality,
            "retry_types": retry_types,
            "steps": [*state.get("steps", []), "validate"],
            "trace": [*state.get("trace", []), *trace_events],
        }

    @staticmethod
    def _issue(image_type: str, code: str, message: str) -> Dict[str, str]:
        return {"type": image_type, "code": code, "message": message}

    def _validate_image(
        self,
        image_type: str,
        image_path: Any,
        result: Dict[str, Any],
    ) -> List[Dict[str, str]]:
        path = self._resolve_local_path(image_path)
        if path is None:
            return [
                self._issue(
                    image_type,
                    "file_not_local",
                    "image path cannot be resolved to a local file",
                )
            ]
        if not path.exists():
            return [
                self._issue(
                    image_type,
                    "file_not_found",
                    f"generated file not found: {path.name}",
                )
            ]

        try:
            from PIL import Image

            with Image.open(path) as image:
                actual_size = image.size
                image.verify()
        except Exception as exc:
            return [
                self._issue(
                    image_type,
                    "unreadable_image",
                    f"image is unreadable: {exc}",
                )
            ]
        if actual_size != (result.get("width"), result.get("height")):
            return [
                self._issue(
                    image_type,
                    "dimension_mismatch",
                    f"provider size {actual_size[0]}x{actual_size[1]} differs from requested size",
                )
            ]
        return []

    def _remove_invalid_images(self, result: Mapping[str, Any]) -> None:
        """Remove local artifacts that failed deterministic validation."""
        for image_path in dict.fromkeys(result.get("images", [])):
            path = self._resolve_local_path(image_path)
            if path is None or not path.exists():
                continue
            try:
                path.unlink()
            except OSError as exc:
                logger.warning("failed to remove invalid image {}: {}", path, exc)

    def _resolve_local_path(self, image_path: Any) -> Optional[Path]:
        if not image_path:
            return None
        text = str(image_path)
        if re.match(r"^[a-z]+://", text, re.IGNORECASE):
            return None
        path = Path(text)
        if path.is_absolute():
            return path
        output_dir = getattr(self.provider, "OUTPUT_DIR", None)
        return Path(output_dir) / path if output_dir else None

    @staticmethod
    def _route_after_validation(state: ImageAgentState) -> str:
        return "retry" if state.get("retry_types") else "finalize"

    def _finalize_node(self, state: ImageAgentState) -> ImageAgentState:
        results = state.get("results", {})
        success_count = sum(item.get("status") == "success" for item in results.values())
        status = (
            "completed"
            if success_count == len(results) and results
            else "partial"
            if success_count
            else "failed"
        )
        return {
            **state,
            "status": status,
            "error": "all requested image modules failed" if status == "failed" else None,
            "steps": [*state.get("steps", []), "finalize"],
            "trace": [
                *state.get("trace", []),
                {
                    "node": "finalize",
                    "status": status,
                    "message": f"suite finished with status {status}",
                },
            ],
        }


def build_image_agent_graph(provider: Any = None) -> ImageAgentGraph:
    """Factory kept small so API handlers and tests can inject a provider."""
    return ImageAgentGraph(provider=provider)


image_agent_graph = ImageAgentGraph()
