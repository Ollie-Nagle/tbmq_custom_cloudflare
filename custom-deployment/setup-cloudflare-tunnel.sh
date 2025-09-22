#!/bin/bash

# This script helps set up a Cloudflare tunnel for TBMQ

# Check if cloudflared is installed
if ! command -v cloudflared &> /dev/null; then
    echo "Error: cloudflared is not installed."
    echo "Please install it from https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/install-and-setup/installation/"
    exit 1
fi

# Check if user is logged in
echo "Checking Cloudflare authentication status..."
cloudflared tunnel login

# Create a new tunnel
echo ""
echo "Creating a new Cloudflare tunnel..."
read -p "Enter a name for your tunnel: " TUNNEL_NAME

# Create the tunnel
TUNNEL_OUTPUT=$(cloudflared tunnel create "$TUNNEL_NAME")
TUNNEL_ID=$(echo "$TUNNEL_OUTPUT" | grep -oP "(?<=Created tunnel ).*(?= with id)")

echo "Tunnel created with ID: $TUNNEL_ID"

# Get the tunnel token
TUNNEL_TOKEN=$(cloudflared tunnel token "$TUNNEL_ID")

# Update the .env file with the token
echo ""
echo "Updating .env file with tunnel token..."
sed -i "s|CLOUDFLARE_TUNNEL_TOKEN=.*|CLOUDFLARE_TUNNEL_TOKEN=$TUNNEL_TOKEN|g" .env

# Create DNS records
echo ""
echo "Setting up DNS records for your tunnel..."
read -p "Enter your domain (e.g., example.com): " DOMAIN

# Create DNS records for MQTT and dashboard
echo "Creating DNS record for mqtt.$DOMAIN..."
cloudflared tunnel route dns "$TUNNEL_ID" "mqtt.$DOMAIN"

echo "Creating DNS record for dashboard.$DOMAIN..."
cloudflared tunnel route dns "$TUNNEL_ID" "dashboard.$DOMAIN"

# Update the config.yml file with the correct hostnames
echo ""
echo "Updating Cloudflare tunnel configuration..."
sed -i "s|mqtt.aptium-scanner.local|mqtt.$DOMAIN|g" cloudflared/config.yml
sed -i "s|dashboard.aptium-scanner.local|dashboard.$DOMAIN|g" cloudflared/config.yml

echo ""
echo "Cloudflare tunnel setup complete!"
echo "Your MQTT broker will be accessible at: wss://mqtt.$DOMAIN/mqtt"
echo "Your dashboard will be accessible at: https://dashboard.$DOMAIN"
echo ""
echo "Start your services with: docker-compose up -d"