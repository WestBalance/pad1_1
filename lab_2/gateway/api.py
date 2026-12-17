from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html
import json
from fastapi import Request, Response, HTTPException
from fastapi.openapi.utils import get_openapi
from fastapi.security import HTTPBearer
from starlette.concurrency import run_in_threadpool
from common.runtime import call, application, authentication
from .config import settings

targets = {
    name: getattr(settings, name.rstrip("s") + "_url")
    for name in ("auth", "users", "projects", "tasks", "comments", "notifications")
}
app = application(settings, dependencies=targets.values(), openapi_url=None)
verify = authentication(settings)
bearer = HTTPBearer(auto_error=False)


@app.api_route(
    "/api/{resource:path}",
    methods=["GET", "POST", "PATCH", "DELETE"],
    include_in_schema=False,
)
async def proxy(resource: str, request: Request):
    if ".." in resource.split("/") or any(char in resource for char in "?#%"):
        raise HTTPException(400, "Invalid path")
    service = resource.split("/")[0]
    if service not in targets:
        raise HTTPException(404, "Unknown service")
    if request.method != "POST" or resource not in ("auth/register", "auth/login"):
        verify(await bearer(request))
    response = await run_in_threadpool(
        call,
        settings,
        targets[service] + "/api/" + resource,
        request.method,
        request,
        content=await request.body(),
        params=request.query_params.multi_items(),
    )
    return Response(
        response.content,
        response.status_code,
        media_type=response.headers.get("content-type"),
    )


@app.get("/openapi.json", include_in_schema=False)
def schema():
    if app.openapi_schema:
        return app.openapi_schema
    merged = get_openapi(title="TaskFlow", version="1.0", routes=app.routes)
    components = merged.setdefault("components", {})
    schemas = components.setdefault("schemas", {})
    for name, url in targets.items():
        spec = call(settings, url + "/openapi.json").json()
        # Prefix component names because services have independent Create/Update schemas.
        spec = json.loads(
            json.dumps(spec).replace(
                "#/components/schemas/", f"#/components/schemas/{name}_"
            )
        )
        for key, value in spec["components"]["schemas"].items():
            schemas[name + "_" + key] = value
        components.setdefault("securitySchemes", {}).update(
            spec["components"].get("securitySchemes", {})
        )
        for path, methods in spec["paths"].items():
            if path.startswith("/api/"):
                for operation in methods.values():
                    operation["tags"] = [name]
                merged["paths"][path] = methods
    app.openapi_schema = merged
    return merged


@app.get("/docs", include_in_schema=False)
def docs():
    return get_swagger_ui_html(openapi_url="/openapi.json", title="TaskFlow")


# Serve the browser client after the API and documentation routes.

app.mount("/", StaticFiles(directory=Path(__file__).with_name("web"), html=True), name="web")
