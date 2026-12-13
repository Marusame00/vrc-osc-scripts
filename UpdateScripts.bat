@echo off
echo [%~n0] Checking for updates...
python -m pip install -r VRCSubs/Requirements.txt -q
python Update/Updatecheck.py
