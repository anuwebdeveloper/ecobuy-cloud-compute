# EcoBuy — Scalable AWS Compute Prototype

*Course:* IHC-Cloud Development — Modular Assignment 2 (Compute Solution)  
*Author:* Anuradha Bishnoi  
*Date:* 26 December 2026  
*Cloud Platform:* Amazon Web Services (ap-south-1, Mumbai)

## Overview
A prototype e-commerce storefront built with *Python (Flask), **HTML5, **Tailwind CSS, and **vanilla JavaScript* to demonstrate horizontal auto-scaling, load balancing, and performance monitoring during unpredictable flash-sale traffic surges.

## Architecture Summary
- *Application Load Balancer (ecobuy-alb):* Distributes HTTP traffic (port 80) across two Availability Zones (ap-south-1a, ap-south-1b) to healthy EC2 instances on port 8080.
- *Auto Scaling Group (ecobuy-asg):* Runs t3.micro instances (Min: 2, Desired: 2, Max: 4) with target tracking at *60% average CPU utilisation*.
- *Health Checks & Monitoring:* ALB checks GET /health; Amazon CloudWatch tracks CPU, request counts, response latency, and high-CPU alerts (>= 70%).

## Project Structure
text
ecobuy-cloud-compute/
├── data/
│   ├── ecommerce_traffic.csv   # Synthetic 24-hour user traffic (peak: 3,400 users)
│   └── system_metrics.json     # Synthetic CPU, memory, latency, and scaling events
├── app.py                      # Flask storefront and API endpoints
├── requirements.txt            # Linux/AWS Python dependencies (Flask, Gunicorn, psutil)
├── user_data.sh                # EC2 Launch Template bootstrap script
├── load_test.py                # Concurrent HTTP load simulator and JSON reporter
├── main.tf                     # Terraform Infrastructure-as-Code definition
├── .gitignore                  # Excludes local cache and temp files
└── README.md                   # Project overview and run guide


> Note: Both files inside data/ contain simulated (synthetic) prototype datasets created for demonstration and scaling analysis.

## API Endpoints
- / — EcoBuy storefront showing live instance ID, Availability Zone, CPU/memory usage, products, and scaling table
- /health — JSON health check endpoint for the ALB Target Group (HTTP 200)
- /api/products — Sample product catalogue in INR
- /api/traffic — Returns records from data/ecommerce_traffic.csv
- /api/metrics — Returns live host metrics alongside data/system_metrics.json
- /api/stress?seconds=15 — Bounded CPU workload endpoint (capped at 60 s) for scaling tests

## Run Locally (Windows / VS Code)
powershell
python -m pip install Flask psutil
python app.py

Open http://127.0.0.1:8080 in your browser.

## Load Testing Against AWS ALB
powershell
python load_test.py --url http://YOUR-ALB-DNS-NAME --requests 120 --concurrency 12 --out baseline_results.json
python load_test.py --url http://YOUR-ALB-DNS-NAME --requests 30 --concurrency 8 --stress --out stress_results.json