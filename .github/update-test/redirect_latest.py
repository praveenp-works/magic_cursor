# mitmproxy addon: make old Magic Cursor builds (which ask GitHub for releases/latest) see the
# v80 candidate on the test-v80 pre-release instead, without touching what real users see.
from mitmproxy import http

def request(flow: http.HTTPFlow):
    if flow.request.pretty_host == "api.github.com" and \
            flow.request.path.startswith("/repos/praveenp-works/magic_cursor/releases/latest"):
        flow.request.path = "/repos/praveenp-works/magic_cursor/releases/tags/test-v80"
        print("REDIRECTED releases/latest -> tags/test-v80")
