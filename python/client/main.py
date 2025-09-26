#!/usr/bin/env python3
"""
Main client application demonstrating both middleware and direct SDK approaches.
"""

import argparse
import sys
import os
import grpc
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import secure_channel_pb2 as securechannel_pb2
import secure_channel_pb2_grpc as securechannel_pb2_grpc
from client_sdk import (
    create_secure_channel,
    perform_attestation,
    create_transparent_channel
)


def demonstrate_middleware_approach():
    """
    Demonstrate Approach 1: Truly Transparent Middleware
    The application code is completely unaware of attestation.
    """
    print("=== Approach 1: Truly Transparent Middleware ===")
    print("Creating transparent channel (attestation happens automatically)...")
    
    # Create transparent channel - application doesn't know about attestation
    secure_channel = create_transparent_channel("localhost:8080")
    try:
        print("Application making normal gRPC call (attestation is transparent)...")
        
        # Application code is completely normal - no knowledge of attestation
        request = securechannel_pb2.AppRequest(data="Hello from transparent middleware!")
        response = secure_channel.ProcessRequest(request)
        
        print(f"✓ Application response: {response.response}")
        print("✓ Truly transparent middleware - application code is unchanged!")
        
    except grpc.RpcError as e:
        print(f"✗ gRPC error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False
    finally:
        secure_channel.close()
    
    return True


def demonstrate_direct_approach():
    """
    Demonstrate Approach 2: Direct SDK Use
    The application explicitly calls the attestation function first.
    """
    print("=== Approach 2: Direct SDK Use ===")
    print("Creating secure channel...")
    
    # Create channel without wrapper
    channel = create_secure_channel("localhost:8080")
    stub = securechannel_pb2_grpc.SecureChannelStub(channel)
    
    try:
        print("Performing explicit attestation...")
        
        # Explicitly perform attestation
        if not perform_attestation(stub):
            print("✗ Attestation failed")
            return False
        
        print("Making application call...")
        
        # Now make the application call
        request = securechannel_pb2.AppRequest(data="Hello from direct client!")
        response = stub.ProcessRequest(request)
        
        print(f"✓ Application response: {response.response}")
        print("✓ Direct SDK approach successful!")
        
    except grpc.RpcError as e:
        print(f"✗ gRPC error: {e}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        return False
    finally:
        channel.close()
    
    return True


def main():
    parser = argparse.ArgumentParser(description="Nested TLS gRPC Client")
    parser.add_argument(
        "--mode", 
        choices=["middleware", "direct"], 
        required=True,
        help="Client mode: 'middleware' for transparent attestation, 'direct' for explicit SDK use"
    )
    
    args = parser.parse_args()
    
    print(f"Starting client in {args.mode} mode...")
    print("=" * 50)
    
    success = False
    
    if args.mode == "middleware":
        success = demonstrate_middleware_approach()
    elif args.mode == "direct":
        success = demonstrate_direct_approach()
    else:
        print(f"Unknown mode: {args.mode}")
        return 1
    
    print("=" * 50)
    if success:
        print("✓ Client demonstration completed successfully!")
        return 0
    else:
        print("✗ Client demonstration failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())