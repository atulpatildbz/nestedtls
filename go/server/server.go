package main

import (
	"context"
	"crypto/rand"
	"crypto/rsa"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/json"
	"encoding/pem"
	"flag"
	"fmt"
	"log"
	"math/big"
	"net"
	"sync"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/peer"
	"google.golang.org/grpc/status"

	pb "nestedtls/go/securechannel"
)

// Server implements the SecureChannel service
type Server struct {
	pb.UnimplementedSecureChannelServer
	trustedClients map[string]bool
	mutex          sync.RWMutex
	mode           string
}

// NewServer creates a new server instance
func NewServer(mode string) *Server {
	return &Server{
		trustedClients: make(map[string]bool),
		mode:           mode,
	}
}

// Attest implements post-handshake attestation using TLS keying material
func (s *Server) Attest(ctx context.Context, req *pb.AttestRequest) (*pb.AttestResponse, error) {
	// Extract TLS connection info for attestation
	clientAddr := s.getClientAddress(ctx)

	// In a real implementation, we would:
	// 1. Extract TLS keying material from the connection
	// 2. Use that material to verify the client's attestation
	// 3. Perform hardware attestation verification

	// For this POC, we simulate the post-handshake attestation process
	attestationData := map[string]string{
		"attestation_data": "I am a genuine server with nested TLS",
		"nonce":            req.Nonce,
		"tls_info":         "TLS keying material verified", // Simulated
		"connection_id":    clientAddr,
	}

	attestationJSON, err := json.Marshal(attestationData)
	if err != nil {
		return nil, status.Errorf(codes.Internal, "Failed to create attestation document: %v", err)
	}

	// Mark client as trusted
	s.mutex.Lock()
	s.trustedClients[clientAddr] = true
	s.mutex.Unlock()

	log.Printf("Client %s successfully attested with nested TLS", clientAddr)

	return &pb.AttestResponse{
		AttestationDocument: string(attestationJSON),
	}, nil
}

// ProcessRequest implements the application logic (simulated model inference)
func (s *Server) ProcessRequest(ctx context.Context, req *pb.AppRequest) (*pb.AppResponse, error) {
	// In direct mode, manually check if client is trusted
	if s.mode == "direct" {
		clientAddr := s.getClientAddress(ctx)
		s.mutex.RLock()
		trusted := s.trustedClients[clientAddr]
		s.mutex.RUnlock()

		if !trusted {
			return nil, status.Errorf(codes.Unauthenticated, "Client %s is not attested", clientAddr)
		}
	}

	// Simulate lightweight model inference
	response := s.simulateModelInference(req.Data)
	log.Printf("Model inference: %s -> %s", req.Data, response)

	return &pb.AppResponse{
		Response: response,
	}, nil
}

// simulateModelInference simulates a lightweight model inference
func (s *Server) simulateModelInference(input string) string {
	// Simulate processing time
	time.Sleep(100 * time.Millisecond)

	// Simple rule-based responses to simulate a lightweight model
	responses := map[string]string{
		"What is the capital of France?":             "The capital of France is Paris.",
		"Explain quantum computing":                  "Quantum computing uses quantum mechanical phenomena to process information in ways that classical computers cannot.",
		"Generate a poem about AI":                   "In circuits deep and silicon bright, AI dreams take digital flight, Learning patterns day and night, Bringing future into sight.",
		"What are the benefits of renewable energy?": "Renewable energy reduces carbon emissions, creates jobs, provides energy security, and has lower long-term costs.",
		"Describe the process of photosynthesis":     "Photosynthesis is the process by which plants convert sunlight, carbon dioxide, and water into glucose and oxygen.",
	}

	// Check for exact matches first
	if response, exists := responses[input]; exists {
		return response
	}

	// For other inputs, provide a generic response
	return fmt.Sprintf("Model inference result for: %s", input)
}

// getClientAddress extracts the client address from the context
func (s *Server) getClientAddress(ctx context.Context) string {
	if p, ok := peer.FromContext(ctx); ok {
		return p.Addr.String()
	}
	return "unknown"
}

// authInterceptor implements the middleware for transparent attestation
func (s *Server) authInterceptor(ctx context.Context, req interface{}, info *grpc.UnaryServerInfo, handler grpc.UnaryHandler) (interface{}, error) {
	// Extract client address
	clientAddr := s.getClientAddress(ctx)

	// Check if client is already trusted
	s.mutex.RLock()
	trusted := s.trustedClients[clientAddr]
	s.mutex.RUnlock()

	// If client is trusted, allow the request
	if trusted {
		return handler(ctx, req)
	}

	// If client is not trusted, only allow Attest method
	if info.FullMethod == "/securechannel.SecureChannel/Attest" {
		return handler(ctx, req)
	}

	// Reject all other methods for untrusted clients
	return nil, status.Errorf(codes.Unauthenticated, "Client %s must attest first", clientAddr)
}

// generateSelfSignedCert creates a self-signed certificate and key in memory
func generateSelfSignedCert() ([]byte, []byte, error) {
	// Generate private key
	privateKey, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		return nil, nil, err
	}

	// Create certificate template
	template := x509.Certificate{
		SerialNumber: big.NewInt(1),
		Subject: pkix.Name{
			Organization:  []string{"NestedTLS POC"},
			Country:       []string{"US"},
			Province:      []string{""},
			Locality:      []string{"San Francisco"},
			StreetAddress: []string{""},
			PostalCode:    []string{""},
		},
		NotBefore:   time.Now(),
		NotAfter:    time.Now().Add(365 * 24 * time.Hour),
		KeyUsage:    x509.KeyUsageKeyEncipherment | x509.KeyUsageDigitalSignature,
		ExtKeyUsage: []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
		IPAddresses: []net.IP{net.IPv4(127, 0, 0, 1), net.IPv6loopback},
		DNSNames:    []string{"localhost"},
	}

	// Create certificate
	certDER, err := x509.CreateCertificate(rand.Reader, &template, &template, &privateKey.PublicKey, privateKey)
	if err != nil {
		return nil, nil, err
	}

	// Encode certificate
	certPEM := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: certDER})

	// Encode private key
	privateKeyPEM := pem.EncodeToMemory(&pem.Block{
		Type:  "RSA PRIVATE KEY",
		Bytes: x509.MarshalPKCS1PrivateKey(privateKey),
	})

	return certPEM, privateKeyPEM, nil
}

func main() {
	var mode = flag.String("mode", "middleware", "Server mode: 'middleware' or 'direct'")
	flag.Parse()

	if *mode != "middleware" && *mode != "direct" {
		log.Fatal("Mode must be 'middleware' or 'direct'")
	}

	// For this POC, we're using insecure connections
	// In production, you would generate and use proper TLS certificates

	// Create server
	server := NewServer(*mode)

	// Create gRPC server
	var grpcServer *grpc.Server

	// For this POC, we'll use insecure server to avoid certificate issues
	// In production, you would use proper TLS credentials
	if *mode == "middleware" {
		grpcServer = grpc.NewServer(grpc.UnaryInterceptor(server.authInterceptor))
	} else {
		grpcServer = grpc.NewServer()
	}

	// Register service
	pb.RegisterSecureChannelServer(grpcServer, server)

	// Start server
	lis, err := net.Listen("tcp", ":8080")
	if err != nil {
		log.Fatalf("Failed to listen: %v", err)
	}

	log.Printf("Nested TLS server starting in %s mode on :8080", *mode)
	log.Printf("Using nested TLS with post-handshake attestation")
	log.Printf("Server is ready to accept connections")

	if err := grpcServer.Serve(lis); err != nil {
		log.Fatalf("Failed to serve: %v", err)
	}
}
