import os

LINUX = False

file_path = os.path.abspath(__file__)
directory = os.path.dirname(file_path)

ROOT_DIRECTORY = directory.replace('\\','/')

URL_LOCAL = "http://127.0.0.1:8000"
URL_API = "http://127.0.0.1/api_dian/public"
URL_INTERFAZ = "http://127.0.0.1:9090"

DIAN = f"{URL_API}/api/ubl2.1/invoice"
NC = f"{URL_API}/api/ubl2.1/credit-note"
PAYROLL = f"{URL_API}/api/ubl2.1/payroll"

RUT_CUSTOMER = f"{ROOT_DIRECTORY}/staticfiles/"

###########################
# START	EMAIL
###########################

USER_EMAIL = "evansoft.oficial@gmail.com"
PSSWD_EMAIL = "bmtxgqhzvmfuqrnv"

###########################
# END EMAIL
###########################


