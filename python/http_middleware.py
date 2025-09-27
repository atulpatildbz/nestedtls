#!/usr/bin/env python3
"""
HTTP Middleware that transparently handles gRPC attestation.
Applications can use normal HTTP libraries like requests, but underneath
it uses gRPC with nested TLS attestation.
"""

import json
import random
import string
import time
import grpc
import requests
from typing import Dict, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import secure_channel_pb2 as securechannel_pb2
import secure_channel_pb2_grpc as securechannel_pb2_grpc


class HTTPToGRPCMiddleware:
    """
    Middleware that intercepts HTTP requests and transparently converts them
    to gRPC calls with attestation. The application uses normal HTTP libraries.
    """
    
    def __init__(self, grpc_server_address: str, http_port: int = 8081):
        self.grpc_server_address = grpc_server_address
        self.http_port = http_port
        self.attested = False
        self.grpc_channel = None
        self.grpc_stub = None
        self._setup_grpc_connection()
    
    def _setup_grpc_connection(self):
        """Setup gRPC connection with attestation"""
        self.grpc_channel = grpc.insecure_channel(self.grpc_server_address)
        self.grpc_stub = securechannel_pb2_grpc.SecureChannelStub(self.grpc_channel)
    
    def _perform_attestation(self):
        """Perform attestation with the gRPC server"""
        if self.attested:
            return True
            
        try:
            # Generate nonce
            nonce = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
            
            # Create attestation request
            attest_request = securechannel_pb2.AttestRequest(nonce=nonce)
            
            # Make attestation call
            response = self.grpc_stub.Attest(attest_request)
            
            # Verify response
            attestation_data = json.loads(response.attestation_document)
            if attestation_data.get('nonce') == nonce:
                self.attested = True
                print(f"✓ HTTP middleware attestation successful")
                return True
            else:
                print(f"✗ HTTP middleware attestation failed: nonce mismatch")
                return False
                
        except Exception as e:
            print(f"✗ HTTP middleware attestation failed: {e}")
            return False
    
    def _handle_http_request(self, method: str, path: str, data: str = None) -> str:
        """Handle HTTP request by converting to gRPC call"""
        # Ensure attestation is done
        if not self.attested:
            if not self._perform_attestation():
                raise Exception("Attestation failed")
        
        # Convert HTTP request to gRPC call
        request = securechannel_pb2.AppRequest(data=data or f"{method} {path}")
        response = self.grpc_stub.ProcessRequest(request)
        return response.response
    
    def start_http_server(self):
        """Start HTTP server that proxies to gRPC"""
        from flask import Flask, request, jsonify
        
        app = Flask(__name__)
        
        @app.route('/', methods=['GET', 'POST'])
        @app.route('/<path:path>', methods=['GET', 'POST'])
        def handle_request(path=''):
            try:
                # Extract data from request
                if request.method == 'POST':
                    if request.is_json:
                        data = json.dumps(request.get_json())
                    else:
                        data = request.get_data(as_text=True)
                else:
                    data = request.args.get('data', '')
                
                # Convert to gRPC call
                response = self._handle_http_request(request.method, path, data)
                
                return jsonify({
                    'status': 'success',
                    'response': response,
                    'method': request.method,
                    'path': path
                })
                
            except Exception as e:
                return jsonify({
                    'status': 'error',
                    'error': str(e)
                }), 500
        
        print(f"HTTP middleware server starting on port {self.http_port}")
        print(f"Proxying to gRPC server at {self.grpc_server_address}")
        app.run(host='0.0.0.0', port=self.http_port, debug=False)
    
    def close(self):
        """Close the gRPC connection"""
        if self.grpc_channel:
            self.grpc_channel.close()


class HTTPClient:
    """
    HTTP client that uses normal requests library.
    The application code is completely unaware of gRPC or attestation.
    """
    
    def __init__(self, base_url: str = "http://localhost:8081"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def get(self, path: str = "", data: str = None):
        """Make GET request"""
        url = f"{self.base_url}/{path}" if path else self.base_url
        params = {'data': data} if data else {}
        response = self.session.get(url, params=params)
        return response.json()
    
    def post(self, path: str = "", data: str = None, json_data: dict = None):
        """Make POST request"""
        url = f"{self.base_url}/{path}" if path else self.base_url
        if json_data:
            response = self.session.post(url, json=json_data)
        else:
            response = self.session.post(url, data=data)
        return response.json()
    
    def inference(self, query: str) -> str:
        """Make inference request - this is what the application would use"""
        response = self.post("/inference", data=query)
        if response['status'] == 'success':
            return response['response']
        else:
            raise Exception(f"Request failed: {response['error']}")


def start_middleware_server(grpc_server_address: str = "localhost:8080", http_port: int = 8081):
    """Start the HTTP middleware server"""
    middleware = HTTPToGRPCMiddleware(grpc_server_address, http_port)
    try:
        middleware.start_http_server()
    except KeyboardInterrupt:
        print("\nShutting down HTTP middleware server...")
    finally:
        middleware.close()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="HTTP to gRPC Middleware")
    parser.add_argument("--grpc-server", default="localhost:8080", help="gRPC server address")
    parser.add_argument("--http-port", type=int, default=8081, help="HTTP server port")
    args = parser.parse_args()
    
    start_middleware_server(args.grpc_server, args.http_port)
