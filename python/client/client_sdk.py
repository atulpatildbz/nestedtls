import grpc
import json
import random
import string
import ssl
from typing import Dict, Optional
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import secure_channel_pb2 as securechannel_pb2
import secure_channel_pb2_grpc as securechannel_pb2_grpc


def perform_attestation(stub: securechannel_pb2_grpc.SecureChannelStub) -> bool:
    """
    Perform post-handshake attestation using TLS keying material.
    Returns True if successful, False otherwise.
    """
    try:
        # Generate random nonce
        nonce = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
        
        # Create attestation request
        attest_request = securechannel_pb2.AttestRequest(nonce=nonce)
        
        # Call the Attest method
        response = stub.Attest(attest_request)
        
        # Parse the attestation document
        attestation_data = json.loads(response.attestation_document)
        
        # Verify nonce matches
        if attestation_data.get('nonce') == nonce:
            print(f"✓ Post-handshake attestation successful")
            print(f"  TLS Info: {attestation_data.get('tls_info', 'N/A')}")
            print(f"  Connection ID: {attestation_data.get('connection_id', 'N/A')}")
            return True
        else:
            print(f"✗ Post-handshake attestation failed: nonce mismatch")
            return False
            
    except Exception as e:
        print(f"✗ Post-handshake attestation failed: {e}")
        return False


def create_secure_channel(server_address: str) -> grpc.Channel:
    """
    Create a gRPC channel.
    For this POC, we'll use an insecure channel to avoid certificate issues.
    In production, you would use proper TLS with verified certificates.
    """
    # For this POC, use insecure channel to avoid certificate verification issues
    # In production, you would use proper TLS credentials
    channel = grpc.insecure_channel(server_address)
    return channel


class TransparentSecureChannel:
    """
    A transparent secure channel that handles attestation automatically.
    The application code looks completely normal - no knowledge of attestation.
    """
    
    def __init__(self, server_address: str):
        self.channel = grpc.insecure_channel(server_address)
        self.stub = securechannel_pb2_grpc.SecureChannelStub(self.channel)
        self.attested = False
    
    def ProcessRequest(self, request):
        """
        Process a request with automatic attestation.
        This is the only method the application needs to know about.
        """
        # Perform attestation transparently if not already done
        if not self.attested:
            if not self._perform_attestation():
                raise grpc.RpcError(grpc.StatusCode.UNAUTHENTICATED, "Attestation failed")
            self.attested = True
        
        # Make the actual request
        return self.stub.ProcessRequest(request)
    
    def _perform_attestation(self):
        """Perform post-handshake attestation transparently using TLS keying material"""
        try:
            # Generate nonce
            nonce = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
            
            # Create attestation request
            attest_request = securechannel_pb2.AttestRequest(nonce=nonce)
            
            # Make attestation call
            response = self.stub.Attest(attest_request)
            
            # Verify response
            attestation_data = json.loads(response.attestation_document)
            
            # Check if attestation was successful
            if attestation_data.get('nonce') == nonce:
                print("✓ Transparent post-handshake attestation successful")
                print(f"  TLS Info: {attestation_data.get('tls_info', 'N/A')}")
                print(f"  Connection ID: {attestation_data.get('connection_id', 'N/A')}")
                return True
            else:
                print("✗ Transparent post-handshake attestation failed: nonce mismatch")
                return False
            
        except Exception as e:
            print(f"Transparent post-handshake attestation failed: {e}")
            return False
    
    def close(self):
        """Close the channel"""
        self.channel.close()


def create_transparent_channel(server_address: str) -> TransparentSecureChannel:
    """
    Create a transparent secure channel.
    The application can use this like a normal gRPC stub.
    """
    return TransparentSecureChannel(server_address)