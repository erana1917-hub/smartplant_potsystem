# PlantCare AI: An Intelligent Plant Monitoring and Management System

## Project Overview
This project is a web-based dashboard designed to help home gardeners and plant enthusiasts manage their indoor plants. The system combines real-time environmental monitoring (simulated), data analytics, and an intelligent assistant to provide personalized care for different plant species.

The primary goal is to solve the common problem of "plant neglect" by providing users with clear health status updates, watering reminders, and an AI-based chatbot for quick problem-solving.

## Key Features
- **Real-time Monitoring Dashboard:** Tracks soil moisture, temperature, humidity, and light intensity.
- **Smart Health Assessment:** Automatically classifies plant health as "Healthy", "Needs Attention", or "Critical" based on sensor readings and specific species requirements.
- **Plant Profile Management:** Allows users to maintain a database of their plants, including species-specific care instructions and images.
- **AI Care Assistant with RAG:** A chatbot that uses Retrieval-Augmented Generation (RAG) to provide accurate answers by searching a local plant knowledge base (`plants_knowledge.json`) before generating a response.
- **Disease Detection:** Built-in vision capabilities to analyze images of plant leaves and identify potential diseases or deficiencies.
- **Historical Data Visualization:** Interactive charts showing trends in environmental conditions over time.
- **Watering Log:** Tracks watering history and calculates suggested next watering dates.

## Technology Stack
- **Backend:** Python (Flask Framework)
- **Frontend:** HTML5, CSS3, JavaScript (using Chart.js for analytics)
- **Database:** SQLite (SQLAlchemy ORM)
- **AI Model:** Google Gemini 1.5 Flash / Flash Lite
- **Knowledge Base:** JSON-based retrieval system (RAG Architecture)

## Implementation Details (How it works)
One of the core components of this project is the **Retrieval-Augmented Generation (RAG)** system. Instead of relying solely on the AI's pre-trained knowledge, the system performs a keyword-based search on a curated local JSON file containing specific care data for common plants. This retrieved context is then passed to the Gemini model, ensuring the advice given is consistent with established gardening practices and specific to the user's plant species.

The system also uses a custom logic engine to compare sensor data against "Care Profiles." For example, an Aloe Vera plant has different moisture and light thresholds compared to a Money Plant. The system detects these differences and generates tailored suggestions (e.g., "Move to a brighter spot" or "Stop watering").

## Setup Instructions

1. **Clone the project:**
   ```bash
   git clone <your-repository-link>
   cd capstonesft
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables:**
   Create a `.env` file in the root directory and add your API key:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   SECRET_KEY=any_random_string
   ```

5. **Run the application:**
   ```bash
   python apps.py
   ```
   The dashboard will be available at `http://127.0.0.1:5000`.

---
**This project was developed as a Capstone Final Year Project.**
