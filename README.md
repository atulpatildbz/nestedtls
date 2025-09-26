# Nested TLS with gRPC Attestation POC

This proof-of-concept demonstrates a secure communication channel using gRPC over TLS with simulated hardware attestation. The solution provides two layers of security:

1. **Outer Connection (Transport):** Standard TLS-over-TCP connection providing encrypted transport
2. **Inner Channel (Attestation & Application):** gRPC channel running inside the TLS connection with application-layer attestation

## Architecture Overview

The POC implements two distinct approaches for handling the attestation handshake:

### Approach 1: Truly Transparent Middleware
- **Go Server:** Uses `grpc.UnaryServerInterceptor` to automatically check client attestation status
- **Python Client:** Uses a transparent wrapper that handles attestation automatically
- **User Experience:** Application code is completely unchanged - no knowledge of attestation at all

### Approach 2: Direct SDK Use
- **Go Server:** Manual attestation checking in the `ProcessRequest` method
- **Python Client:** Explicit SDK function calls for attestation
- **User Experience:** Application must explicitly call attestation functions

## Project Structure

```
nestedtls/
├── secure_channel.proto          # Protobuf service definition
├── go/
│   └── server/
│       └── server.go            # Go gRPC server with both modes
├── python/
│   └── client/
│       ├── client_sdk.py        # Python client SDK and interceptor
│       └── main.py              # Python client application
└── README.md                    # This file
```

## How to Run the POC

### 1. Prerequisites
- Go (version 1.18+)
- Python (version 3.8+)
- `grpcio-tools` for Python

Install Python dependencies:
```bash
pip install grpcio grpcio-tools
```

### 2. Generate gRPC Code
First, compile the Protobuf definition for both Go and Python.

**For Go:**
```sh
protoc --go_out=. --go_opt=paths=source_relative \
    --go-grpc_out=. --go-grpc_opt=paths=source_relative \
    secure_channel.proto
```

**For Python:**
```sh
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. secure_channel.proto
```

### 3. Run the Server
The server can run in two modes. Open a terminal and run:

**Middleware Mode:**
```sh
go run go/server/server.go --mode=middleware
```

**Direct SDK Mode:**
```sh
go run go/server/server.go --mode=direct
```

### 4. Run the Client
In a separate terminal, you can test the client against the running server.

**Demonstrate Truly Transparent Middleware (Approach 1):**
The output should show the application making a direct call to `ProcessRequest` and getting a response, with the attestation happening transparently.
```sh
python python/client/main.py --mode=middleware
```

**Demonstrate Direct SDK Use (Approach 2):**
The output should show the application explicitly calling the attestation function first, then calling `ProcessRequest`.
```sh
python python/client/main.py --mode=direct
```

**Demonstrate Private Model Inference:**
This shows how a real application would use the secure channel for private inference without any knowledge of attestation.
```sh
python python/model_inference_client.py
```

## Technical Implementation Details

### Simulated Attestation Protocol

The attestation handshake follows this flow:

1. Client generates a random nonce
2. Client calls server's `Attest` gRPC method with the nonce
3. Server creates JSON: `{"attestation_data": "I am a genuine server", "nonce": "<client_nonce>"}`
4. Server returns the JSON to the client
5. Client verifies the nonce matches the one it sent
6. If verification succeeds, the connection is marked as "trusted"

### Connection State Management

**Go Server:**
- Maintains a thread-safe map: `map[string]bool`
- Key: Client's remote address (e.g., `"127.0.0.1:12345"`)
- Value: `true` if client has successfully attested

**Python Client:**
- Maintains a dictionary: `trusted_servers = {}`
- Key: Server's target address (e.g., `"localhost:8080"`)
- Value: `true` if server has been successfully attested

### Security Features

- **Self-signed TLS certificates:** Generated in-memory for self-contained operation
- **Stateful connection tracking:** Each client connection is individually tracked
- **Automatic attestation:** Middleware approach handles attestation transparently
- **Error handling:** Proper gRPC error codes for authentication failures

## Expected Output

### Truly Transparent Middleware Mode
```
Starting client in middleware mode...
==================================================
=== Approach 1: Truly Transparent Middleware ===
Creating transparent channel (attestation happens automatically)...
Application making normal gRPC call (attestation is transparent)...
✓ Application response: The capital of France is Paris.
✓ Truly transparent middleware - application code is unchanged!
==================================================
✓ Client demonstration completed successfully!
```

### Direct Mode
```
Starting client in direct mode...
==================================================
=== Approach 2: Direct SDK Use ===
Creating secure channel...
Performing explicit attestation...
✓ Explicit attestation successful
Making application call...
✓ Application response: Model inference result for: Hello from direct client!
✓ Direct SDK approach successful!
==================================================
✓ Client demonstration completed successfully!
```

### Private Model Inference
```
Private Inference with Nested TLS Attestation
==================================================
=== Private Model Inference with Transparent Attestation ===
This demonstrates how a real application would use secure channels
without any knowledge of the underlying attestation process.

Running inference requests (attestation is transparent)...
------------------------------------------------------------
Request 1: What is the capital of France?
Response: The capital of France is Paris.
Latency: 136.35ms
------------------------------------------------------------
Request 2: Explain quantum computing
Response: Quantum computing uses quantum mechanical phenomena to process information in ways that classical computers cannot.
Latency: 102.16ms
------------------------------------------------------------
✓ All inference requests completed successfully!
✓ Attestation was completely transparent to the application!
```

## Key Features

- **Self-contained:** No external dependencies for certificates or attestation
- **Two approaches:** Demonstrates both transparent and explicit attestation patterns
- **Production-ready patterns:** Uses standard gRPC interceptors and error handling
- **Educational:** Clear separation of concerns between transport and application security
- **Extensible:** Easy to replace simulated attestation with real hardware attestation
- **Private Inference Example:** Demonstrates real-world usage with lightweight model inference
- **Truly Transparent:** Application code is completely unchanged - no knowledge of attestation

## Security Considerations

This is a proof-of-concept for educational purposes. In production:

- Replace simulated attestation with real hardware attestation (Intel SGX, AMD SEV, etc.)
- Use proper certificate authorities for TLS certificates
- Implement additional security measures like certificate pinning
- Add proper logging and monitoring for security events
- Consider rate limiting and other DoS protections
