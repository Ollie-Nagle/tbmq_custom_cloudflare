#!/usr/bin/env python3

import jwt
import datetime
import argparse
import uuid
import json

def generate_token(client_id, issuer, secret_key, expiration_days=30):
    """
    Generate a JWT token for MQTT client authentication
    
    Args:
        client_id (str): The client ID to authenticate
        issuer (str): The token issuer (usually 'tbmq')
        secret_key (str): The secret key used to sign the token
        expiration_days (int): Number of days until token expiration
        
    Returns:
        str: The generated JWT token
    """
    now = datetime.datetime.utcnow()
    expiry = now + datetime.timedelta(days=expiration_days)
    
    payload = {
        'sub': client_id,
        'iss': issuer,
        'iat': now,
        'exp': expiry,
        'jti': str(uuid.uuid4()),
        # Add custom claims for topic permissions
        'permissions': {
            'pubsub': [
                # Customize these topics based on whether this is a device or application
                f'v1/{client_id}/#',
                'shared/#'
            ]
        }
    }
    
    token = jwt.encode(payload, secret_key, algorithm='HS256')
    return token

def main():
    parser = argparse.ArgumentParser(description='Generate JWT token for MQTT client authentication')
    parser.add_argument('--client-id', required=True, help='Client ID for the MQTT client')
    parser.add_argument('--issuer', default='tbmq', help='Token issuer (default: tbmq)')
    parser.add_argument('--secret-key', required=True, help='Secret key for signing the token')
    parser.add_argument('--expiration-days', type=int, default=30, help='Token expiration in days (default: 30)')
    parser.add_argument('--client-type', choices=['device', 'application'], required=True, 
                        help='Client type (device or application)')
    
    args = parser.parse_args()
    
    # Adjust permissions based on client type
    if args.client_type == 'device':
        permissions = {
            'pubsub': [
                f'v1/devices/{args.client_id}/#',  # Device can publish/subscribe to its own topics
                'shared/devices/#'                 # Shared device topics
            ]
        }
    else:  # application
        permissions = {
            'pubsub': [
                'v1/applications/#',               # Application can access all application topics
                f'v1/applications/{args.client_id}/#',  # Application's specific topics
                'shared/applications/#'            # Shared application topics
            ],
            'sub': [
                'v1/processed/devices/#'           # Can subscribe to processed device data
            ]
        }
    
    now = datetime.datetime.utcnow()
    expiry = now + datetime.timedelta(days=args.expiration_days)
    
    payload = {
        'sub': args.client_id,
        'iss': args.issuer,
        'iat': now,
        'exp': expiry,
        'jti': str(uuid.uuid4()),
        'permissions': permissions
    }
    
    token = jwt.encode(payload, args.secret_key, algorithm='HS256')
    
    print(f"JWT Token for {args.client_type} '{args.client_id}':")
    print(token)
    print("\nToken details:")
    print(json.dumps(payload, indent=2, default=str))
    print(f"\nExpires: {expiry}")

if __name__ == "__main__":
    main()