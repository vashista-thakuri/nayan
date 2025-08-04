# nayan
AI Assistant

Powershell: \
python -m venv venv \
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process \
venv\Scripts\Activate \
python -m pip install --upgrade pip \
pip install -r requirements.txt
python main/app.py

Terminal: \
python3 -m venv venv \
source venv/bin/activate \
python -m pip install --upgrade pip \
pip install -r requirements.txt \
python main/app.py