import requests

url = 'http://192.168.10.1:5000'
dict = {'go_left': 'Go Left'}

x = requests.post(url, data='go_right')
print(x)