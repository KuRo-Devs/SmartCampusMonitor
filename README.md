# Smart Campus Monitor

A lightweight system that detects and logs people entering/exiting school areas using YOLO and OpenCV.

## Features
- Real-time human detection
- Logging with timestamp and location
- Daily reports (entries per hour)
- Web dashboard with live camera feed

## Deployment
- Hosted on Azure Ubuntu VM
- HTTPS + WebSocket proxy via Nginx
- DNS: wbjcyw.eduvoclass.online

## Setup Guide (Commands)
- sudo apt update -y && sudo apt upgrade -y
- sudo apt install git python3-venv nginx certbot python3-certbot-nginx -y
- git clone https://github.com/KuRo-Devs/SmartCampusMonitor.git
- cd SmartCampusMonitor
- python3 -m venv .venv
- 
