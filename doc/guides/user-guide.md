# User Guide -- Amazon Cross-Border E-Commerce Agent

A comprehensive guide for using the Amazon intelligent operations agent.

---

## Table of Contents

- [Getting Started](#getting-started)
- [Dashboard Overview](#dashboard-overview)
- [Product Sourcing Center](#product-sourcing-center)
- [Title Workshop](#title-workshop)
- [Image Workshop](#image-workshop)
- [Listing Management](#listing-management)
- [Operations Monitoring](#operations-monitoring)
- [Smart Pipeline](#smart-pipeline)
- [System Settings](#system-settings)
- [Troubleshooting](#troubleshooting)

---

## Getting Started

### First Login

1. Open the application at http://localhost:1003
2. Log in with the default admin credentials:
   - **Username:** `admin`
   - **Password:** `admin123`
3. **Important:** Change the default password immediately after first login (Settings > Users > Change Password)

### Initial Setup

After logging in for the first time, complete these steps:

1. **Configure AI Service Keys** (Settings > AI Settings):
   - Enter your MiMo API key (required for title generation)
   - Enter your Volcengine API key (required for AI image generation)
   - Optionally add Claude or OpenAI API keys as backup

2. **Add Your Amazon Store** (Store Management > Add Store):
   - Enter your Seller ID
   - Select marketplace (US, UK, DE, JP)
   - Configure API credentials

3. **Configure Proxy Settings** (Settings > Proxy Settings) if using a proxy for crawling

### Navigation

The main navigation is on the left sidebar:

| Section | Purpose |
|---------|---------|
| Dashboard | Overview statistics and quick actions |
| Product Center | Product sourcing and management |
| Title Workshop | AI-powered title generation |
| Image Workshop | Template-based image creation |
| Listing Management | Review and publish listings |
| Operations Monitoring | Real-time alerts and metrics |
| Smart Pipeline | End-to-end automation |
| Store Management | Amazon store configuration |
| System Settings | Application configuration |

---

## Dashboard Overview

The dashboard provides a real-time overview of your operations:

### Key Metrics Cards

- **Today's New Products:** Number of products added today
- **Pending Review:** Listings waiting for approval
- **Published:** Total active listings on Amazon
- **Active Alerts:** Number of unresolved monitoring alerts

### Charts

- **Listing Trend:** 7-day, 30-day, or 90-day view of listing activity
- **Category Distribution:** Pie chart of product categories
- **Inventory Trend:** Stock level changes over time

### Quick Actions

- **Start Pipeline:** Begin a new end-to-end workflow
- **Review Listings:** Jump to pending review queue
- **View Alerts:** See active monitoring alerts

---

## Product Sourcing Center

### Adding Products Manually

1. Go to **Product Center** > **Add Product**
2. Fill in the product details:
   - Chinese title (for internal reference)
   - English title (for Amazon)
   - Category and sub-category
   - Brand name
   - Selling points (bullet points)
3. Add SKUs with pricing, dimensions, and UPC codes
4. Click **Save**

### Crawling from 1688

1. Go to **Product Center** > **Crawl from 1688**
2. Paste one or more 1688 product URLs
3. Select the target store
4. Click **Start Crawl**
5. The system will automatically:
   - Extract product images, title, price, and specifications
   - Create product and SKU records
   - Download and store product images

**Note:** Ensure you have logged into 1688 first (Settings > 1688 Account > Login)

### Crawling Amazon Competitors

1. Go to **Product Center** > **Analyze Competitors**
2. Enter the ASIN or Amazon product URL
3. The system extracts:
   - Title, price, rating, review count
   - BSR ranking, bullet points
   - Estimated monthly sales
4. Use this data for title optimization and pricing decisions

### Exporting Data

- Click **Export CSV** on the product list page
- Select the fields to include
- The file downloads automatically

---

## Title Workshop

### Generating Titles with AI

1. Select a product from the list
2. Click **Generate Titles**
3. Configure generation options:
   - **Target Keywords:** Enter comma-separated keywords
   - **Language:** English (default), or other supported languages
   - **Count:** Number of title variants to generate (1-10)
   - **AI Model:** MiMo (default), Claude, or GPT-4
4. Click **Generate**
5. Review the generated titles, each with:
   - Title text
   - AI score (1-10)
   - Included keywords
   - Optimization suggestions

### Managing Keywords

1. Go to **Title Workshop** > **Keyword Library**
2. Import keywords from CSV or add manually
3. Each keyword shows:
   - Monthly search volume
   - Competition level (low/medium/high)
   - CPC (cost per click)
4. Use keyword data to optimize title generation

### Selecting and Using Titles

1. Review all generated title variants
2. Click **Use This Title** on your preferred option
3. The selected title is automatically assigned to the product for listing

### Title Compliance Check

Before using a title, run a compliance check:

1. Click **Check Compliance** on any title
2. The system validates against Amazon rules:
   - Maximum length (200 characters)
   - Prohibited words (best, #1, etc.)
   - Required elements (brand, product type)
3. Fix any issues flagged by the checker

---

## Image Workshop

### Using Built-in Templates

1. Go to **Image Workshop** > **Generate Images**
2. Select a SKU
3. Choose image types to generate:
   - **Main Image:** White background product photo
   - **Scene Image:** Product in a lifestyle setting
   - **Info Image:** Feature highlights with text callouts
   - **Size Chart:** Dimension reference image
4. Select a template for each type
5. Click **Generate**

### AI Image Generation

For AI-generated images (requires Volcengine API key):

1. Go to **Image Workshop** > **AI Generate**
2. Enter a text prompt describing the desired image
3. Set dimensions (default: 1024x1024)
4. Click **Generate**
5. Preview and download the result

### Batch Image Processing

1. Select multiple SKUs from the list
2. Click **Batch Generate**
3. Choose the template set to apply
4. The system processes all SKUs in the background
5. Progress is shown in the task queue

### Custom Templates

1. Go to **Image Workshop** > **Templates**
2. Click **Create Template**
3. Configure the template:
   - Name and type (main/scene/info/size)
   - Canvas size (default: 2000x2000)
   - Background color or image
   - Layer positions and sizes
4. Save and use in future generations

---

## Listing Management

### Review Workflow

1. Go to **Listing Management** > **Pending Review**
2. Each listing shows:
   - Product and SKU details
   - Selected title
   - Generated images
   - Pricing information
3. Review actions:
   - **Approve:** Mark as ready for publishing
   - **Reject:** Send back for revision with a note
   - **Edit:** Modify listing details directly

### Publishing Listings

1. After approval, click **Publish** on a listing
2. The system:
   - Validates all required fields
   - Runs compliance checks
   - Submits to Amazon via RPA or API
3. Monitor publishing progress in real-time
4. On success, the Amazon ASIN and URL are recorded

### Handling Failed Listings

If a listing fails to publish:

1. Check the error message in the listing detail
2. Common failures:
   - Missing required fields
   - UPC code conflicts
   - Category restrictions
   - Amazon validation errors
3. Fix the issue and click **Retry**

---

## Operations Monitoring

### Setting Up Monitors

1. Go to **Operations Monitoring** > **Settings**
2. Configure thresholds:
   - **Inventory Alert:** Trigger when stock < 50 units
   - **Price Alert:** Trigger on > 10% price change
   - **Review Alert:** Trigger on reviews < 3 stars
   - **BSR Alert:** Trigger on > 20% rank drop
3. Select monitoring frequency (30 min to 24 hours)

### Viewing Alerts

1. Go to **Operations Monitoring** > **Alerts**
2. Each alert shows:
   - SKU and product name
   - Alert type and severity
   - Current value vs. threshold
   - Timestamp
3. Actions:
   - **Acknowledge:** Mark as seen
   - **Dismiss:** Ignore this alert
   - **Escalate:** Flag for urgent attention

### Dashboard Metrics

- **Total SKUs Monitored:** Active monitoring count
- **Low Stock Items:** SKUs below inventory threshold
- **Price Change Alerts:** Competitor price movements
- **Negative Reviews:** Recent unfavorable reviews

---

## Smart Pipeline

The Smart Pipeline automates the entire workflow from product sourcing to listing publication.

### Starting a Pipeline

1. Go to **Smart Pipeline** > **New Pipeline**
2. Choose input type:
   - **Keyword:** Search and source by keyword
   - **URL:** Import from a 1688 product URL
   - **ASIN:** Analyze an existing Amazon product
3. Enter the input value and select target store
4. Click **Start**

### Pipeline Stages

The pipeline runs through these stages:

1. **Research:** Source products and analyze competitors
2. **Title:** Generate optimized titles with AI
3. **Image:** Create product images from templates
4. **Validate:** Run compliance checks
5. **Publish:** Submit to Amazon (requires approval)

### Managing Pipeline Execution

- **View Progress:** Real-time stage-by-stage status
- **Approve Stages:** Some stages require manual approval before proceeding
- **Retry Failed Stages:** Re-run a failed stage without restarting the pipeline
- **Cancel Pipeline:** Stop execution at any point
- **SSE Events:** Subscribe to real-time progress updates via the events endpoint

---

## System Settings

### AI Configuration

- **MiMo API Key:** Primary AI service for title generation
- **Volcengine API Key:** AI image generation service
- **Claude API Key:** Backup text generation
- **OpenAI API Key:** Backup text generation
- **Test Connection:** Verify API keys are working

### Proxy Settings

- **HTTP Proxy:** For crawler requests
- **Proxy Rotation:** Enable automatic proxy rotation
- **Timeout:** Request timeout in seconds (default: 30)

### Notification Settings

- **SMTP Server:** Email notification configuration
- **Alert Recipients:** Email addresses for monitoring alerts
- **Notification Types:** Select which events trigger notifications

### Monitor Thresholds

- Inventory alert threshold (units)
- Price change threshold (percentage)
- Review rating alert threshold (stars)
- BSR rank change threshold (percentage)

### User Management (Admin Only)

- Create, edit, and delete user accounts
- Assign roles: `admin`, `operator`, `viewer`
- Enable/disable user accounts

### Audit Logs

- View all user actions in the system
- Filter by user, action type, date range
- Export logs for compliance reporting

---

## Troubleshooting

### Common Issues

**Cannot log in:**
- Verify the username and password are correct
- Check if the backend service is running (http://localhost:2001/health)
- Clear browser cache and cookies

**Title generation fails:**
- Verify your MiMo API key is set correctly (Settings > AI Settings > Test Connection)
- Check if you have API credits remaining
- Try switching to a different AI model

**Image generation fails:**
- Verify your Volcengine API key is configured
- Check that MinIO storage is running
- Ensure the product has at least one source image

**Crawling returns no data:**
- Verify 1688 login status (Settings > 1688 Account > Check Status)
- Check proxy settings if using a proxy
- Ensure the URL format is correct

**Listing publish fails:**
- Check the error message in the listing detail
- Verify Amazon store credentials are valid
- Run the compliance checker to find issues
- Ensure the UPC code is not already in use

**Dashboard shows no data:**
- Verify database connection (check backend logs)
- Ensure products have been added to the system
- Check that monitoring is enabled for your SKUs

### Getting Help

- Check the API documentation at http://localhost:2001/docs
- Review backend logs: `docker-compose logs backend`
- Review the [Deployment Guide](./deployment.md) for infrastructure issues

---

*Last updated: 2026-05-28*
