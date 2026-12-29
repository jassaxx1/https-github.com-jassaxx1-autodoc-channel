import http.server,sys,os
R={'/three/':'/tmp/npm/three-0.188.0/package/'}
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s,p):
        p=p.split('?')[0]
        for k,v in R.items():
            if p.startswith(k): return v+p[len(k):]
        return '/tmp/x'+p
    def log_message(s,*a): pass
http.server.ThreadingHTTPServer(('127.0.0.1',8123),H).serve_forever()
