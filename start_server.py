import os
from api_server import app

if __name__ == '__main__':
    port = int(os.getenv('PORT', 8000))
    print(f"Starting RAFAIL server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)
