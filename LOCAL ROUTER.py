from werkzeug.serving import run_simple
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from flask import Flask

# 1. Import your SAGE AI app
from sage_app import app as sage_app

# 2. Create a fake, temporary Portfolio app just for local testing
portfolio_app = Flask(__name__)
@portfolio_app.route('/')
def home():
    return "<h1>Local Portfolio</h1><a href='/sage'>Go to SAGE AI</a>"

# 3. Create the exact Traffic Router you use on PythonAnywhere
application = DispatcherMiddleware(portfolio_app, {
    '/sage': sage_app
})

# 4. Run the local server
if __name__ == '__main__':
    print("Starting local server with /sage router...")
    # Runs on http://localhost:5000
    run_simple('localhost', 5000, application, use_reloader=True)
