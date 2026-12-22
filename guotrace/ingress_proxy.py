"""HTTP reverse proxy behind HA ingress, forwarding to the local HTTPS server."""
import os

from aiohttp import ClientSession, ClientTimeout, TCPConnector, web

BIND_IP = os.getenv('BIND_IP', '127.0.0.1')
PORT = os.getenv('PORT', '18445')
PUBLIC_HOST = f'{BIND_IP}:{PORT}'
PUBLIC_ORIGIN = f'https://{PUBLIC_HOST}'
UPSTREAM = 'https://127.0.0.1:8443'
INGRESS_PORT = int(os.getenv('INGRESS_PORT', '8099'))
HOP_BY_HOP = {
    'connection', 'keep-alive', 'proxy-authenticate', 'proxy-authorization',
    'te', 'trailer', 'trailers', 'transfer-encoding', 'upgrade',
    'content-length', 'host',
}


async def handle(request):
    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP}
    headers['Host'] = PUBLIC_HOST
    if 'Origin' in headers:
        headers['Origin'] = PUBLIC_ORIGIN
    headers['X-GT-Ingress'] = '1'
    body = await request.read()
    client = request.app['client']
    async with client.request(
        request.method,
        UPSTREAM + request.raw_path,
        headers=headers,
        data=body if body else None,
        allow_redirects=False,
    ) as upstream:
        payload = await upstream.read()
        response = web.StreamResponse(status=upstream.status, reason=upstream.reason)
        for name, value in upstream.headers.items():
            lname = name.lower()
            if lname in HOP_BY_HOP:
                continue
            if lname == 'content-security-policy':
                value = value.replace("frame-ancestors 'none'", "frame-ancestors 'self'")
            elif lname == 'x-frame-options':
                value = 'SAMEORIGIN'
            response.headers.add(name, value)
        await response.prepare(request)
        if payload:
            await response.write(payload)
        await response.write_eof()
        return response


async def client_ctx(app):
    app['client'] = ClientSession(
        connector=TCPConnector(ssl=False),
        auto_decompress=False,
        timeout=ClientTimeout(total=180, sock_connect=10),
    )
    yield
    await app['client'].close()


app = web.Application(client_max_size=2 * 1024 * 1024)
app.cleanup_ctx.append(client_ctx)
app.router.add_route('*', '/{tail:.*}', handle)

if __name__ == '__main__':
    web.run_app(app, host='0.0.0.0', port=INGRESS_PORT, access_log=None)
