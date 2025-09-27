#!/usr/bin/env python3
"""
Simple example showing how an application would use the standard requests library.
The application has no knowledge of gRPC or attestation - it just makes HTTP requests.
"""

import requests
import time


def simple_inference_app():
    """
    This is how a real application would work.
    It just uses the standard requests library - no knowledge of gRPC or attestation.
    """
    print("=== Simple Application Using Standard requests Library ===")
    print("This application has no knowledge of gRPC or attestation.")
    print("It just makes normal HTTP requests.\n")
    
    # This is what the application code looks like - completely normal HTTP
    base_url = "http://localhost:8081"
    
    # Health check
    print("1. Health Check")
    response = requests.get(f"{base_url}/health", params={"data": "Health check"})
    print(f"   Status: {response.json()['status']}")
    print(f"   Response: {response.json()['response']}")
    print()
    
    # Inference requests
    queries = [
        "What is the capital of France?",
        "Explain quantum computing",
        "Generate a poem about AI"
    ]
    
    for i, query in enumerate(queries, 2):
        print(f"{i}. Inference Request: {query}")
        
        start_time = time.time()
        response = requests.post(f"{base_url}/inference", data=query)
        end_time = time.time()
        
        result = response.json()
        print(f"   Response: {result['response']}")
        print(f"   Latency: {(end_time - start_time)*1000:.2f}ms")
        print()
    
    print("✓ Application completed successfully!")
    print("✓ Used only standard HTTP libraries!")
    print("✓ No knowledge of gRPC or attestation!")


def main():
    print("Simple Application with Transparent gRPC Attestation")
    print("=" * 55)
    print("This shows how applications can use standard HTTP libraries")
    print("while the middleware handles all gRPC attestation complexity.\n")
    
    try:
        simple_inference_app()
        return 0
    except Exception as e:
        print(f"✗ Application failed: {e}")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
