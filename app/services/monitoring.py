import time
import httpx


async def check_service(url: str) -> dict:
    start_time = time.perf_counter()

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)

        response_time = round(
            (time.perf_counter() - start_time) * 1000, 2
        )

        return {
            "url": url,
            "status": "healthy" if response.is_success else "unhealthy",
            "http_status": response.status_code,
            "response_time_ms": response_time,
            "error": None,
        }

    except httpx.TimeoutException:
        return {
            "url": url,
            "status": "unhealthy",
            "http_status": None,
            "response_time_ms": round(
                (time.perf_counter() - start_time) * 1000, 2
            ),
            "error": "Request timed out",
        }

    except httpx.RequestError as exc:
        return {
            "url": url,
            "status": "unhealthy",
            "http_status": None,
            "response_time_ms": round(
                (time.perf_counter() - start_time) * 1000, 2
            ),
            "error": str(exc),
        }
