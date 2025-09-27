#!/usr/bin/env python3
"""
HTTP Client Example - Shows how applications can use normal HTTP libraries
while the middleware handles all gRPC attestation complexity transparently.
"""

import requests
import time
import json
from http_middleware import HTTPClient


def demonstrate_http_client():
    """
    Demonstrate how an application would use normal HTTP libraries.
    The application has no knowledge of gRPC or attestation.
    """
    print("=== HTTP Client with Transparent gRPC Attestation ===")
    print("This shows how applications can use normal HTTP libraries")
    print("while the middleware handles all gRPC complexity transparently.\n")
    
    # Create HTTP client - this is what the application would use
    client = HTTPClient("http://localhost:8081")
    
    try:
        # Test different types of requests
        test_cases = [
            {
                "method": "GET",
                "path": "health",
                "data": "Health check request"
            },
            {
                "method": "POST", 
                "path": "inference",
                "data": "What is the capital of France?"
            },
            {
                "method": "POST",
                "path": "inference", 
                "data": "Explain quantum computing"
            },
            {
                "method": "POST",
                "path": "inference",
                "data": "Generate a poem about AI"
            }
        ]
        
        print("Making HTTP requests (gRPC attestation is transparent)...")
        print("-" * 60)
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"Request {i}: {test_case['method']} /{test_case['path']}")
            print(f"Data: {test_case['data']}")
            
            start_time = time.time()
            
            if test_case['method'] == 'GET':
                response = client.get(test_case['path'], test_case['data'])
            else:
                response = client.post(test_case['path'], test_case['data'])
            
            end_time = time.time()
            
            print(f"Response: {response['response']}")
            print(f"Status: {response['status']}")
            print(f"Latency: {(end_time - start_time)*1000:.2f}ms")
            print("-" * 60)
            
            time.sleep(0.5)
        
        print("✓ All HTTP requests completed successfully!")
        print("✓ gRPC attestation was completely transparent!")
        
    except Exception as e:
        print(f"✗ HTTP request failed: {e}")
        return False
    
    return True


def demonstrate_inference_client():
    """
    Demonstrate a more realistic inference client using normal HTTP.
    """
    print("\n=== Private Inference with HTTP Client ===")
    print("This shows how a real inference application would work.\n")
    
    client = HTTPClient("http://localhost:8081")
    
    try:
        # Simulate multiple inference requests
        queries = [
            "What is the capital of France?",
            "Explain quantum computing", 
            "Generate a poem about AI",
            "What are the benefits of renewable energy?",
            "Describe the process of photosynthesis"
        ]
        
        print("Running inference requests via HTTP...")
        print("-" * 50)
        
        for i, query in enumerate(queries, 1):
            print(f"Inference {i}: {query}")
            
            start_time = time.time()
            response = client.inference(query)
            end_time = time.time()
            
            print(f"Response: {response}")
            print(f"Latency: {(end_time - start_time)*1000:.2f}ms")
            print("-" * 50)
            
            time.sleep(0.5)
        
        print("✓ All inference requests completed successfully!")
        print("✓ The application used normal HTTP libraries!")
        
    except Exception as e:
        print(f"✗ Inference failed: {e}")
        return False
    
    return True


def main():
    print("HTTP Client with Transparent gRPC Attestation")
    print("=" * 50)
    print("This demonstrates how applications can use normal HTTP libraries")
    print("while the middleware handles all gRPC attestation complexity.\n")
    
    # Test basic HTTP functionality
    success1 = demonstrate_http_client()
    
    # Test inference functionality  
    success2 = demonstrate_inference_client()
    
    if success1 and success2:
        print("\n✓ HTTP client demonstration completed successfully!")
        print("The application used normal HTTP libraries with transparent gRPC attestation!")
        return 0
    else:
        print("\n✗ HTTP client demonstration failed!")
        return 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
