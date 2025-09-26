**Objective:**

You are an expert Go and Python software engineer specializing in secure communication protocols and gRPC. Your task is to create a self-contained, runnable proof-of-concept (POC) to evaluate using gRPC for a nested, attested TLS connection. The end-user application communicates via standard HTTP, but the underlying SDK that secures the connection will use this gRPC channel internally.

Your task is to write the code for this POC in two distinct approaches. Do not use real hardware attestation; instead, simulate it using a simple nonce-based challenge-response protocol.

---

### **Problem Statement**

We need to establish a secure channel between a client and a server running in a simulated Trusted Execution Environment (TEE). This channel must provide a guarantee that the server is a genuine, attested workload. The solution involves two layers of communication:

1.  **Outer Connection (Transport):** A standard TLS-over-TCP connection. This provides an encrypted pipe.
2.  **Inner Channel (Attestation & Application):** A gRPC channel that runs *inside* the outer TLS connection. This inner channel has its own application-layer handshake to perform a simulated attestation check *before* allowing any real application data to flow.

The user's application should not be concerned with the complexity of the inner gRPC channel. It should interact with a simple SDK or middleware that handles the security transparently.

---

### **Core Concepts to Implement**

1.  **gRPC Service Definition:** You will define a gRPC service with two distinct functions:
    *   An `Attest` function for the simulated attestation handshake.
    *   A `ProcessRequest` function for the actual application logic (an echo service).

2.  **Simulated Attestation Handshake:** The flow must be as follows:
    *   The client generates a unique, random string `nonce`.
    *   The client calls the server's `Attest` gRPC method, sending the `nonce`.
    *   The server receives the `nonce` and creates a JSON string `{"attestation_data": "I am a genuine server", "nonce": "<the_nonce_from_client>"}`.
    *   The server sends this JSON string back to the client.
    *   The client verifies that the `nonce` in the response matches the `nonce` it sent. If it matches, the channel is considered "trusted." If not, the connection must be terminated.

---

### **Key Technical Requirement: Connection State Tracking**

To manage which connections are "trusted," you must implement the following stateful logic:

*   **Go Server:** The server must maintain a thread-safe map, e.g., `map[string]bool`. The key will be the client's remote address string (e.g., `"127.0.0.1:12345"`), obtainable via the `grpc.Peer` package. The value will be `true` if that client has successfully attested.
*   **Python Client:** The client SDK/interceptor must maintain a simple dictionary, e.g., `trusted_servers = {}`. The key will be the server's target address string (e.g., `"localhost:8080"`), and the value will be `true` if that server has been successfully attested.

---

### **POC Implementation: Two Approaches**

#### **Approach 1: Transparent Middleware (Client in Python, Server in Go)**

The goal is to make the attestation handshake completely transparent to the application developer.

*   **Go Server:** Implement a `grpc.UnaryServerInterceptor`. This interceptor will:
    1.  Extract the client's address using `grpc.Peer`.
    2.  Check the state map. If the client is already trusted, allow the request to pass.
    3.  If the client is not trusted, check if the method being called is `/SecureChannel/Attest`. If it is, allow it to pass.
    4.  If the client is not trusted and the method is *not* `Attest`, reject the call with a gRPC `Unauthenticated` error.
    5.  The `Attest` method, upon success, must update the state map for that client's address to `true`.

*   **Python Client:** Implement a `grpc.ClientInterceptor`. This interceptor will:
    1.  Check its state dictionary for the server's address before making any call.
    2.  If the server is not trusted, the interceptor must *first* perform the `Attest` handshake.
    3.  If the `Attest` handshake is successful, it updates the state dictionary to `true` and then proceeds with the original, intended call.
    4.  If the `Attest` handshake fails, it must raise a `grpc.RpcError` with a status code of `grpc.StatusCode.UNAUTHENTICATED`.

#### **Approach 2: Direct SDK Use (Client in Python, Server in Go)**

The goal is to show a non-transparent, explicit SDK interaction.

*   **Go Server:** The gRPC server will **not** use an interceptor. The logic to check the state map (keyed by client peer address) will be manually coded at the beginning of the `ProcessRequest` method. If the client is not trusted, `ProcessRequest` will immediately return a `Unauthenticated` error.

*   **Python Client:** The client will **not** use an interceptor. The main application code must explicitly call an SDK-like function first, `sdk.perform_attestation(stub)`. Only after that function returns successfully can the application proceed to call `stub.ProcessRequest()`.

---

### **Implementation Steps & Deliverables**

Please provide the complete, runnable code, structured as follows.

**1. Protobuf Definition (`secure_channel.proto`):**
*   Create `secure_channel.proto`.
*   Define service `SecureChannel` with `Attest` and `ProcessRequest` RPCs.
*   Define messages: `AttestRequest` (string nonce), `AttestResponse` (string attestation_document), `AppRequest` (string data), `AppResponse` (string response).

**2. Go Server (`go/server/server.go`):**
*   Implement the `SecureChannel` service.
*   Include a command-line flag `--mode` that accepts `middleware` or `direct` to switch between the two approaches.
*   **Crucially, include a function that generates a self-signed TLS certificate and key in memory using Go's `crypto/x509` and `crypto/tls` libraries.** The server should use this generated certificate for its outer TLS layer, making the POC self-contained.

**3. Python Client (`python/client/`):**
*   **`client_sdk.py`:**
    *   Contains the `AttestationClientInterceptor` class for Approach 1.
    *   Contains the `perform_attestation(stub)` function for Approach 2.
    *   Contains a helper function to create the secure gRPC channel using the server's self-signed certificate.
*   **`main.py`:**
    *   Uses a command-line flag `--mode` (`middleware` or `direct`) to demonstrate the two approaches.
    *   The application logic should be simple: call `ProcessRequest` and print the response.

**4. Documentation (`README.md`):**
*   Create a `README.md` file in the root directory.
*   Explain the project's purpose and the two approaches.
*   Provide these exact, step-by-step instructions for running the POC:

    ```markdown
    ## How to Run the POC

    ### 1. Prerequisites
    - Go (version 1.18+)
    - Python (version 3.8+)
    - `grpcio-tools` for Python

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

    **Demonstrate Transparent Middleware (Approach 1):**
    The output should show the application making a direct call to `ProcessRequest` and getting a response, with the attestation happening transparently.
    ```sh
    python python/client/main.py --mode=middleware
    ```

    **Demonstrate Direct SDK Use (Approach 2):**
    The output should show the application explicitly calling the attestation function first, then calling `ProcessRequest`.
    ```sh
    python python/client/main.py --mode=direct
    ```
    ```

**Constraints:**
*   The entire project must be self-contained and runnable using only the provided code and standard Go/Python tooling.
*   Focus on the protocol flow and state management. The simulated attestation can be simple and does not require real cryptography.

Please proceed with generating the specified files.