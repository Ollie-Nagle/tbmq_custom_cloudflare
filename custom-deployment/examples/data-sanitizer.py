#!/usr/bin/env python3

import paho.mqtt.client as mqtt
import ssl
import time
import json
import argparse
import logging
import re
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Data-Sanitizer")

class DataSanitizer:
    def __init__(self, broker_host, broker_port, client_id, jwt_token, use_wss=True):
        self.broker_host = broker_host
        self.broker_port = broker_port
        self.client_id = client_id
        self.jwt_token = jwt_token
        self.use_wss = use_wss
        self.client = None
        self.connected = False
        
        # Topic structure
        self.device_data_topic = "v1/devices/+/telemetry"  # Listen to all device telemetry
        self.processed_data_topic = "v1/processed/devices/{device_id}/data"
        
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            logger.info(f"Connected to MQTT broker at {self.broker_host}:{self.broker_port}")
            self.connected = True
            
            # Subscribe to device telemetry
            client.subscribe(self.device_data_topic)
            logger.info(f"Subscribed to {self.device_data_topic}")
        else:
            logger.error(f"Failed to connect to MQTT broker, return code: {rc}")
            
    def on_disconnect(self, client, userdata, rc):
        logger.info("Disconnected from MQTT broker")
        self.connected = False
        
    def on_message(self, client, userdata, msg):
        try:
            logger.info(f"Received message on topic {msg.topic}: {msg.payload.decode()}")
            
            # Extract device ID from topic
            match = re.match(r"v1/devices/([^/]+)/telemetry", msg.topic)
            if match:
                device_id = match.group(1)
                payload = json.loads(msg.payload.decode())
                
                # Process and sanitize the data
                processed_data = self.sanitize_data(device_id, payload)
                
                # Publish processed data
                if processed_data:
                    self.publish_processed_data(device_id, processed_data)
                
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            
    def sanitize_data(self, device_id, data):
        """
        Sanitize and validate data from devices before forwarding to applications
        
        This is where you would implement your data validation, sanitization,
        and transformation logic to ensure that only safe, validated data
        reaches the applications.
        """
        logger.info(f"Sanitizing data from device {device_id}")
        
        # Create a new object for sanitized data
        sanitized = {}
        
        # Add processing metadata
        sanitized["_metadata"] = {
            "processed_timestamp": datetime.now().isoformat(),
            "source_device": device_id,
            "sanitizer_id": self.client_id
        }
        
        # Example sanitization rules:
        
        # 1. Copy allowed fields with validation
        if "timestamp" in data:
            # Validate timestamp format
            try:
                # Attempt to parse the timestamp
                datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
                sanitized["timestamp"] = data["timestamp"]
            except (ValueError, AttributeError):
                # If invalid, use current time
                sanitized["timestamp"] = datetime.now().isoformat()
        else:
            sanitized["timestamp"] = datetime.now().isoformat()
            
        # 2. Validate numeric values
        if "temperature" in data:
            try:
                temp = float(data["temperature"])
                # Apply range validation
                if -50 <= temp <= 150:
                    sanitized["temperature"] = temp
                else:
                    logger.warning(f"Temperature out of valid range: {temp}")
            except (ValueError, TypeError):
                logger.warning(f"Invalid temperature value: {data['temperature']}")
                
        if "battery" in data:
            try:
                battery = int(data["battery"])
                # Apply range validation
                if 0 <= battery <= 100:
                    sanitized["battery"] = battery
                else:
                    logger.warning(f"Battery level out of valid range: {battery}")
            except (ValueError, TypeError):
                logger.warning(f"Invalid battery value: {data['battery']}")
                
        # 3. Validate string fields with whitelist approach
        if "status" in data and isinstance(data["status"], str):
            # Only allow specific status values
            valid_statuses = ["idle", "scanning", "processing", "error"]
            if data["status"] in valid_statuses:
                sanitized["status"] = data["status"]
            else:
                logger.warning(f"Invalid status value: {data['status']}")
                sanitized["status"] = "unknown"
                
        # 4. Handle complex data structures if present
        if "scan_data" in data and isinstance(data["scan_data"], dict):
            # Create sanitized scan data object
            sanitized["scan_data"] = {}
            
            # Process scan data fields
            scan_data = data["scan_data"]
            
            # Example: Extract and validate scan resolution
            if "resolution" in scan_data:
                try:
                    resolution = float(scan_data["resolution"])
                    if 0.1 <= resolution <= 10.0:
                        sanitized["scan_data"]["resolution"] = resolution
                    else:
                        logger.warning(f"Resolution out of valid range: {resolution}")
                except (ValueError, TypeError):
                    logger.warning(f"Invalid resolution value: {scan_data['resolution']}")
        
        logger.info(f"Sanitized data: {sanitized}")
        return sanitized
            
    def publish_processed_data(self, device_id, data):
        """Publish processed and sanitized data to the application topic"""
        if not self.connected:
            logger.warning("Not connected to MQTT broker, cannot publish data")
            return False
            
        # Format the topic with the device ID
        topic = self.processed_data_topic.format(device_id=device_id)
        
        # Convert data to JSON
        payload = json.dumps(data)
        
        # Publish the processed data
        result = self.client.publish(topic, payload)
        
        if result.rc == 0:
            logger.info(f"Published processed data for device {device_id}")
            return True
        else:
            logger.error(f"Failed to publish processed data, error code: {result.rc}")
            return False
            
    def connect(self):
        # Create MQTT client instance
        self.client = mqtt.Client(client_id=self.client_id, transport="websockets")
        
        # Set up JWT token authentication
        self.client.username_pw_set(username=self.client_id, password=self.jwt_token)
        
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
            # Disconnect from the broker
            self.client.loop_stop()
            self.client.disconnect()
            logger.info("Disconnected from MQTT broker")
            
    def run(self):
        """Run the data sanitizer service"""
        try:
            logger.info("Data sanitizer service started")
            
            # Keep the service running
            while self.connected:
                time.sleep(1)
                
        except KeyboardInterrupt:
            logger.info("Data sanitizer service stopped by user")
        finally:
            self.disconnect()

def main():
    parser = argparse.ArgumentParser(description="Data Sanitizer for MQTT")
    parser.add_argument("--host", required=True, help="MQTT broker hostname")
    parser.add_argument("--port", type=int, default=443, help="MQTT broker port (default: 443)")
    parser.add_argument("--client-id", required=True, help="Client ID for the sanitizer")
    parser.add_argument("--token", required=True, help="JWT token for authentication")
    parser.add_argument("--no-wss", action="store_true", help="Disable WebSocket Secure (WSS)")
    
    args = parser.parse_args()
    
    # Create and connect the sanitizer
    sanitizer = DataSanitizer(
        broker_host=args.host,
        broker_port=args.port,
        client_id=args.client_id,
        jwt_token=args.token,
        use_wss=not args.no_wss
    )
    
    if sanitizer.connect():
        # Wait for connection to establish
        time.sleep(2)
        
        if sanitizer.connected:
            # Run the sanitizer service
            sanitizer.run()
        else:
            logger.error("Failed to establish connection to MQTT broker")
    else:
        logger.error("Failed to connect to MQTT broker")

if __name__ == "__main__":
    main()