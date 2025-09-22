#!/usr/bin/env python3

import paho.mqtt.client as mqtt
import ssl
import time
import json
import argparse
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Application-MQTT-Client")

# MQTT Client class for applications
class ApplicationMQTTClient:
    def __init__(self, broker_host, broker_port, app_id, jwt_token, use_wss=True):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.app_id = app_id
        self.jwt_token = jwt_token
        self.use_wss = use_wss
        self.client = None
        self.connected = False
        
        # Topic structure
        self.base_topic = f"v1/applications/{app_id}"
        self.device_data_topic = "v1/processed/devices/#"  # Subscribe to all processed device data
        self.command_topic = f"{self.base_topic}/commands"
        self.status_topic = f"{self.base_topic}/status"
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            self.connected = True
            
            # Subscribe to processed device data
            client.subscribe(self.device_data_topic)
            
            # Publish online status
            self.publish_status("online")
        else:
            logger.error(f"Failed to connect to MQTT broker, return code: {rc}")
            
    def on_disconnect(self, client, userdata, rc):
        logger.info("Disconnected from MQTT broker")
        self.connected = False
        
    def on_message(self, client, userdata, msg):
        try:
            logger.info(f"Received message on topic {msg.topic}: {msg.payload.decode()}")
            
            # Handle processed device data
            if msg.topic.startswith("v1/processed/devices/"):
                device_id = msg.topic.split('/')[3]
                payload = json.loads(msg.payload.decode())
                self.handle_device_data(device_id, payload)
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            
    def handle_device_data(self, device_id, data):
        logger.info(f"Handling data from device {device_id}: {data}")
        
        # Implement application-specific logic here
        # This is where you would process the sanitized data from devices
        
        # Example: Log the data
        logger.info(f"Processed data from device {device_id}: {json.dumps(data, indent=2)}")
            
    def send_command_to_device(self, device_id, command, payload=None):
        if not self.connected:
            logger.warning("Not connected to MQTT broker, cannot send command")
            return False
            
        # Topic for sending commands to devices
        command_topic = f"v1/devices/{device_id}/commands/{command}"
        
        # Default empty payload if none provided
        if payload is None:
            payload = {}
            
        message = json.dumps(payload)
        result = self.client.publish(command_topic, message)
        
        if result.rc == 0:
            logger.info(f"Sent command '{command}' to device {device_id}")
            return True
        else:
            logger.error(f"Failed to send command, error code: {result.rc}")
            return False
            
    def publish_status(self, status):
        if not self.connected and status != "offline":
            logger.warning("Not connected to MQTT broker, cannot publish status")
            return False
            
        payload = json.dumps({
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "app_id": self.app_id
        })
        
        result = self.client.publish(self.status_topic, payload, retain=True)
        
        if result.rc == 0:
            logger.info(f"Published status: {status}")
            return True
        else:
            logger.error(f"Failed to publish status, error code: {result.rc}")
            return False
            
    def connect(self):
        # Create MQTT client instance
        self.client = mqtt.Client(client_id=self.app_id, transport="websockets")
        
        # Set up JWT token authentication
        self.client.username_pw_set(username=self.app_id, password=self.jwt_token)
        
        # Set up TLS/SSL for secure connection
        if self.use_wss:
            self.client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
            self.client.tls_insecure_set(True)  # For development only, remove in production
        
        # Set up callbacks
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        
        # Set WebSocket path
        self.client.ws_set_options(path="/mqtt")
        
        try:
            # Connect to the broker
            logger.info(f"Connecting to MQTT broker at {self.broker_host}:{self.broker_port}")
            self.client.connect(self.broker_host, self.broker_port)
            
            # Start the network loop
            self.client.loop_start()
            return True
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")
            return False
            
    def disconnect(self):
        if self.connected:
            # Publish offline status before disconnecting
            self.publish_status("offline")
            
            # Disconnect from the broker
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("Disconnected from MQTT broker")
            
    def interactive_mode(self):
        """Interactive mode for sending commands to devices"""
        try:
            print("\nInteractive Application Client")
            print("==============================")
            print("Available commands:")
            print("  list                - List connected devices")
            print("  send <device_id> <command> [payload] - Send command to device")
            print("  exit                - Exit the application")
            print("")
            
            while self.connected:
                cmd = input("> ").strip()
                
                if cmd == "exit":
                    break
                elif cmd == "list":
                    print("Feature not implemented: Would list connected devices")
                elif cmd.startswith("send "):
                    parts = cmd.split(" ", 3)
                    if len(parts) < 3:
                        print("Usage: send <device_id> <command> [payload]")
                        continue
                        
                    device_id = parts[1]
                    command = parts[2]
                    payload = json.loads(parts[3]) if len(parts) > 3 else None
                    
                    if self.send_command_to_device(device_id, command, payload):
                        print(f"Command '{command}' sent to device {device_id}")
                    else:
                        print(f"Failed to send command to device {device_id}")
                else:
                    print("Unknown command. Type 'exit' to quit.")
                    
        except KeyboardInterrupt:
            logger.info("Interactive mode stopped by user")
        finally:
            self.disconnect()

def main():
    parser = argparse.ArgumentParser(description="MQTT Client for Applications")
    parser.add_argument("--host", required=True, help="MQTT broker hostname")
    parser.add_argument("--port", type=int, default=443, help="MQTT broker port (default: 443)")
    parser.add_argument("--app-id", required=True, help="Application ID")
    parser.add_argument("--token", required=True, help="JWT token for authentication")
    parser.add_argument("--no-wss", action="store_true", help="Disable WebSocket Secure (WSS)")
    
    args = parser.parse_args()
    
    # Create and connect the client
    client = ApplicationMQTTClient(
        broker_host=args.host,
        broker_port=args.port,
        app_id=args.app_id,
        jwt_token=args.token,
        use_wss=not args.no_wss
    )
    
    if client.connect():
        # Wait for connection to establish
        time.sleep(2)
        
        if client.connected:
            # Start interactive mode
            client.interactive_mode()
        else:
            logger.error("Failed to establish connection to MQTT broker")
    else:
        logger.error("Failed to connect to MQTT broker")

if __name__ == "__main__":
    main()