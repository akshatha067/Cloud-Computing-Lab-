@echo off
title Official Kubernetes Dashboard Proxy
echo ============================================================
echo  Starting Official Kubernetes Dashboard Proxy
echo  Opening browser to:
echo  http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/
echo ============================================================
echo.
echo Use the token inside admin-token.txt to sign in!
echo.
start http://localhost:8001/api/v1/namespaces/kubernetes-dashboard/services/https:kubernetes-dashboard:/proxy/
kubectl proxy
pause
