import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from http.server import BaseHTTPRequestHandler, HTTPServer

print("Started")

class Serv(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == '/':
            self.path = '/server.html'
        try:
            file_to_open = open(self.path[1:]).read()
            self.send_response(200)
        except:
            file_to_open = "File not found"
            self.send_response(404)
        self.end_headers()
        self.wfile.write(bytes(file_to_open, 'utf-8'))

httpd = HTTPServer(("0.0.0.0", 5000),Serv)
httpd.serve_forever()

print("Serving")