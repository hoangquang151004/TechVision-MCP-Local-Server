from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from mcp.server.sse import SseServerTransport
from src.core.mcp_server import app

def create_web_app():
    transport = SseServerTransport("/messages")
    web_app = Starlette(debug=True)

    web_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @web_app.route("/sse", methods=["GET"])
    async def handle_sse(request):
        async with transport.connect_sse(
            request.scope, request.receive, request._send
        ) as endpoint:
            await app.run(
                endpoint[0],
                endpoint[1],
                app.create_initialization_options(),
            )

    @web_app.route("/messages", methods=["POST"])
    async def handle_messages(request):
        await transport.handle_post_message(
            request.scope, request.receive, request._send
        )
        
    return web_app
