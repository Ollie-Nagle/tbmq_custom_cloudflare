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
logger = logging.getLogger("Scanner-MQTT-Client")

# MQTT Client class for scanner devices
class ScannerMQTTClient:
    def __init__(self, broker_host, broker_port, device_id, jwt_token, use_wss=True):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.device_id = device_id
        self.jwt_token = jwt_token
        self.use_wss = use_wss
        self.client = None
        self.connected = False
        
        # Topic structure
        self.base_topic = f"v1/devices/{device_id}"
        self.telemetry_topic = f"{self.base_topic}/telemetry"
        self.command_topic = f"{self.base_topic}/commands/#"
        self.status_topic = f"{self.base_topic}/status"
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            self.connected = True
            
            # Subscribe to command topic to receive commands
            client.subscribe(self.command_topic)
            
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
            
            # Handle commands
            if msg.topic.startswith(f"{self.base_topic}/commands/"):
                command = msg.topic.split('/')[-1]
                payload = json.loads(msg.payload.decode())
                self.handle_command(command, payload)
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            
    def handle_command(self, command, payload):
        logger.info(f"Handling command: {command} with payload: {payload}")
        
        # Implement command handling logic here
        if command == "capture":
            logger.info("Executing capture command")
            # Simulate capture process
            time.sleep(2)
            self.publish_telemetry({
                "event": "capture_complete",
                "timestamp": datetime.now().isoformat(),
                "status": "success"
            })
        elif command == "configure":
            logger.info(f"Applying configuration: {payload}")
            # Apply configuration
            self.publish_telemetry({
                "event": "configuration_applied",
                "timestamp": datetime.now().isoformat(),
                "config": payload
            })
        else:
            logger.warning(f"Unknown command: {command}")
            
    def publish_telemetry(self, data):
        if not self.connected:
            logger.warning("Not connected to MQTT broker, cannot publish telemetry")
            return False
            
        payload = json.dumps(data)
        result = self.client.publish(self.telemetry_topic, payload)
        
        if result.rc == 0:
            logger.info(f"Published telemetry: {payload}")
            return True
        else:
            logger.error(f"Failed to publish telemetry, error code: {result.rc}")
            return False
            
    def publish_status(self, status):
        if not self.connected and status != "offline":
            logger.warning("Not connected to MQTT broker, cannot publish status")
            return False
            
        payload = json.dumps({
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "device_id": self.device_id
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
        self.client = mqtt.Client(client_id=self.device_id, transport="websockets")
        
        # Set up JWT token authentication
        self.client.username_pw_set(username=self.device_id, password=self.jwt_token)
        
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
            
    def simulate_scanner(self, interval=10):
        """Simulate scanner operation by sending periodic telemetry"""
        try:
            while self.connected:
                # Generate simulated telemetry data
                telemetry = {
                    "timestamp": datetime.now().isoformat(),
                    "temperature": 45.5,  # Simulated temperature
                    "battery": 85,        # Simulated battery level
                    "status": "idle",     # Simulated status
                    "scan_count": 0       # Simulated scan count
                }
                
                # Publish telemetry
                self.publish_telemetry(telemetry)
                
                # Wait for the next interval
                time.sleep(interval)
                
        except KeyboardInterrupt:
            logger.info("Scanner simulation stopped by user")
            self.disconnect()

def main():
    parser = argparse.ArgumentParser(description="MQTT Client for Scanner Devices")
    parser.add_argument("--host", required=True, help="MQTT broker hostname")
    parser.add_argument("--port", type=int, default=443, help="MQTT broker port (default: 443)")
    parser.add_argument("--device-id", required=True, help="Device ID")
    parser.add_argument("--token", required=True, help="JWT token for authentication")
    parser.add_argument("--no-wss", action="store_true", help="Disable WebSocket Secure (WSS)")
    parser.add_argument("--interval", type=int, default=10, help="Telemetry interval in seconds (default: 10)")
    
    args = parser.parse_args()
    
    # Create and connect the client
    client = ScannerMQTTClient(
        broker_host=args.host,
        broker_port=args.port,
        device_id=args.device_id,
        jwt_token=args.token,
        use_wss=not args.no_wss
    )
    
    if client.connect():
        # Wait for connection to establish
        time.sleep(2)
        
        if client.connected:
            # Start simulating scanner operation
            client.simulate_scanner(interval=args.interval)
        else:
            logger.error("Failed to establish connection to MQTT broker")
    else:
        logger.error("Failed to connect to MQTT broker")

if __name__ == "__main__":
    main()