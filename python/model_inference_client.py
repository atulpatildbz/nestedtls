#!/usr/bin/env python3
"""
Model inference client demonstrating transparent attestation for private inference.
This shows how a real application would use the secure channel without knowing about attestation.
"""

import sys
import os
import grpc
import numpy as np
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import secure_channel_pb2 as securechannel_pb2
import secure_channel_pb2_grpc as securechannel_pb2_grpc
from python.client.client_sdk import create_transparent_channel


class ModelInferenceClient:
    """
    A model inference client that uses transparent attestation.
    The application code is completely unaware of the security layer.
    """
    
    def __init__(self, server_address: str):
        # Create transparent channel - attestation happens automatically
        self.secure_channel = create_transparent_channel(server_address)
    
    def run_inference(self, input_data: str) -> str:
        """
        Run model inference. This is normal application code.
        The attestation happens transparently in the background.
        """
        # This is normal application code - no knowledge of attestation
        request = securechannel_pb2.AppRequest(data=input_data)
        response = self.secure_channel.ProcessRequest(request)
        return response.response
    
    def close(self):
        """Close the connection"""
        self.secure_channel.close()


def simulate_model_inference():
    """
    Simulate a private inference scenario with transparent attestation.
    """
    print("=== Private Model Inference with Transparent Attestation ===")
    print("This demonstrates how a real application would use secure channels")
    print("without any knowledge of the underlying attestation process.\n")
    
    # Create inference client
    client = ModelInferenceClient("localhost:8080")
    
    try:
        # Simulate multiple inference requests
        test_inputs = [
            "What is the capital of France?",
            "Explain quantum computing",
            "Generate a poem about AI",
            "What are the benefits of renewable energy?",
            "Describe the process of photosynthesis"
        ]
        
        print("Running inference requests (attestation is transparent)...")
        print("-" * 60)
        
        for i, input_text in enumerate(test_inputs, 1):
            print(f"Request {i}: {input_text}")
            
            # This is normal application code - no attestation knowledge
            start_time = time.time()
            response = client.run_inference(input_text)
            end_time = time.time()
            
            print(f"Response: {response}")
            print(f"Latency: {(end_time - start_time)*1000:.2f}ms")
            print("-" * 60)
            
            # Small delay to simulate real usage
            time.sleep(0.5)
        
        print("✓ All inference requests completed successfully!")
        print("✓ Attestation was completely transparent to the application!")
        
    except Exception as e:
        print(f"✗ Inference failed: {e}")
        return False
    finally:
        client.close()
    
    return True


def main():
    print("Private Inference with Nested TLS Attestation")
    print("=" * 50)
    
    success = simulate_model_inference()
    
    if success:
        print("\n✓ Private inference demonstration completed successfully!")
        print("The application code was completely unaware of the attestation process.")
        return 0
    else:
        print("\n✗ Private inference demonstration failed!")
        return 1


if __name__ == "__main__":
    sys.exit(main())
