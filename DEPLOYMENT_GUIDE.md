# Deployment Guide for Corporate Monitoring App

This guide walks you through deploying the Corporate Monitoring application for free using **Render** (recommended for Flask/Python) or **Vercel**.

## Prerequisites
- A GitHub account.
- The project pushed to a GitHub repository (instructions included below).
- Accounts on [Render](https://render.com) or [Vercel](https://vercel.com).

## Option 1: Deploy to Render (Recommended)
Render provides excellent native support for Python/Flask apps.

1.  **Sign up/Login to Render**: Go to [dashboard.render.com](https://dashboard.render.com/).
2.  **Create New Web Service**:
    - Click **New +** and select **Web Service**.
    - Connect your GitHub account and select your repository `corporate-monitoring`.
3.  **Configure Settings**:
    - **Name**: Choose a name (e.g., `corporate-monitor`).
    - **Runtime**: `Python 3`.
    - **Build Command**: `pip install -r requirements.txt`.
    - **Start Command**: `gunicorn app:app`.
    - **Instance Type**: Select **Free**.
4.  **Environment Variables**:
    - Scroll down to "Environment Variables".
    - Add `SECRET_KEY` (generate a random string).
    - If using Supabase, add your `SUPABASE_URL` and `SUPABASE_KEY` here as well.
5.  **Deploy**:
    - Click **Create Web Service**.
    - Render will start building. Once "Live", your app will be accessible at the provided `.onrender.com` URL.

> [!NOTE]
> The app currently uses SQLite (`chronos.db`). On Render's free tier, the filesystem is ephemeral, meaning database changes will be lost on restart. For production, consider connecting to a hosted PostgreSQL database (Render offers a free Postgres tier too) or using Supabase fully.

## Option 2: Deploy to Vercel
Vercel is great for serverless, but requires `vercel.json` configuration (already included).

1.  **Install Vercel CLI** (Optional) or use the Dashboard.
2.  **Dashboard Method**:
    - Go to [vercel.com](https://vercel.com) and log in.
    - Click **Add New...** > **Project**.
    - Import your GitHub repository.
3.  **Configure Project**:
    - **Framework Preset**: Other.
    - **Root Directory**: `./`.
4.  **Environment Variables**:
    - Add `SECRET_KEY`, `SUPABASE_URL`, etc.
5.  **Deploy**:
    - Click **Deploy**. Vercel will build and assign a URL.

## Git Push Instructions
If you haven't pushed your code to GitHub yet:

1.  Open your terminal in the project folder.
2.  Initialize Git:
    ```bash
    git init
    ```
3.  Add all files:
    ```bash
    git add .
    ```
4.  Commit changes:
    ```bash
    git commit -m "Ready for deployment"
    ```
5.  Link to GitHub (replace with your repo URL):
    ```bash
    git remote add origin https://github.com/Lakshyabh1509/corporate-monitoring-.git
    ```
6.  Push:
    ```bash
    git push -u origin master
    ```

## Post-Deployment
- **Database**: If using SQLite, remember data resets.
- **Supabase**: Ensure your Supabase project is active and tables are created if you rely on it.
