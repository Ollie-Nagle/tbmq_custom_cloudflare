# TBMQ Custom Cloudflare Implementation

This directory contains a custom implementation of ThingsBoard Message Queue (TBMQ) with Cloudflare tunnel integration for secure WebSocket connections. This setup is designed for IoT scanner devices that need to communicate with applications through a secure, sandboxed environment.

## Architecture Overview

The architecture consists of the following components:

1. **TBMQ Broker**: Handles MQTT messaging between devices and applications
2. **Cloudflare Tunnel**: Provides secure access to the MQTT broker from the internet
3. **Integration Executor**: Processes and sanitizes data between devices and applications
4. **PostgreSQL**: Stores TBMQ data
5. **Kafka**: Handles message queuing

## Prerequisites

- Docker and Docker Compose
- Cloudflare account with Zero Trust enabled
- A registered domain in Cloudflare

## Setup Instructions

### 1. Create a Cloudflare Tunnel

1. Log in to your Cloudflare Zero Trust dashboard
2. Navigate to Access > Tunnels
3. Click "Create a tunnel"
4. Give your tunnel a name (e.g., "aptium-scanner-tunnel")
5. Copy the token provided by Cloudflare

### 2. Configure the Environment

1. Edit the `.env` file and replace `your_cloudflare_tunnel_token_here` with the token from Cloudflare
2. Update the JWT signing key if needed
3. If your SSL key is password-protected, add the password to the `SSL_KEY_PASSWORD` variable

### 3. Generate SSL Certificates

Run the certificate generation script:

```bash
./generate-certs.sh
```

This will create self-signed certificates in the `certificates` directory.

### 4. Configure Cloudflare DNS

In your Cloudflare DNS settings, add the following records:

1. `mqtt.aptium-scanner.local` - CNAME record pointing to your tunnel
2. `dashboard.aptium-scanner.local` - CNAME record pointing to your tunnel

### 5. Start the Services

```bash
docker-compose up -d
```

## Authentication

This setup uses JWT token-based authentication for MQTT clients. To generate a token for a device or application:

1. Access the TBMQ dashboard at `https://dashboard.aptium-scanner.local`
2. Create a new client with appropriate permissions
3. Generate a JWT token for the client

## Connection Information

### For Scanner Devices

Scanner devices should connect using the following parameters:

- **Protocol**: MQTT over WSS (WebSocket Secure)
- **Host**: mqtt.aptium-scanner.local
- **Port**: 443 (default HTTPS port, handled by Cloudflare)
- **Path**: /mqtt (default WebSocket path)
- **Authentication**: JWT token

Example connection string:
```
wss://mqtt.aptium-scanner.local/mqtt
```

### For Applications

Applications should connect using the same parameters as devices but with different authentication credentials and topic subscriptions.

## Security Considerations

1. **Isolation**: Devices and applications are isolated through topic permissions
2. **Data Sanitization**: All data from devices is processed by the Integration Executor before being made available to applications
3. **Secure Communication**: All communication is encrypted using WSS (WebSocket Secure)
4. **Authentication**: JWT tokens are used for authentication and authorization

## Troubleshooting

### Checking Logs

```bash
# TBMQ Broker logs
docker logs tbmq-broker

# Cloudflare Tunnel logs
docker logs tbmq-cloudflared

# Integration Executor logs
docker logs tbmq-integration-executor
```

### Common Issues

1. **Connection Refused**: Check if the Cloudflare tunnel is running and properly configured
2. **Authentication Failed**: Verify the JWT token is valid and not expired
3. **Cannot Connect to WebSocket**: Ensure the WSS port (8085) is properly exposed and configured in TBMQ

## Additional Resources

- [TBMQ Documentation](https://thingsboard.io/docs/mqtt-broker/getting-started/)
- [Cloudflare Tunnel Documentation](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/)
- [MQTT WebSocket Documentation](http://docs.oasis-open.org/mqtt/mqtt/v3.1.1/os/mqtt-v3.1.1-os.html#_Toc398718127)