from netmiko import ConnectHandler


d = {

    "device_type": "cisco_ios",

    "host": "192.168.77.7",

    "username": "nabil",

    "password": "nabil123",

    "secret": "nabil"

}


c = ConnectHandler(**d)


print("=== PROMPT AWAL ===")

print(c.find_prompt())


print("\n=== MASUK ENABLE ===")

print(c.enable())

print(c.find_prompt())


print("\n=== PERINTAH SHOW VERSION ===")

print(c.send_command("show version"))


c.disconnect()

