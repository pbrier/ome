# Securing your OpenMower

The default settings of the OpenMower software are great if you want to play 
around, but having all ports open and a default password is not the **most** 
secure setup ;-)


## Use a public key for ssh access

If you want to access the robot via SSH (and do now want to type the 
password every time), use a public key. In Linux do the following (assuming 
your robot in on the network and named `openmower.local`):

```
$ ssh-keygen -f ~/.ssh/openmower
$ ssh-copy-id  -i ~/.ssh/openmower.pub openmower@openmower.local
```
You do not need to use a password in the 1st step (but you can for more security), 
and you need to use the openmower password when prompted by the 2nd command.


## Change the default password (or remove it altogether)

Login via the web-ssh terminal on `http://openmower.local:7681/` and
issue the following command:
```
$ passwd 
```
The rest is self explanatory. 

You can also remove the ability to use the  password for ssh login 
if you have properly configured the public key access in
the previous step (do not loose your private key file, or you're lost!).

```
# Set the 'PasswordAuthentication' option to 'no' in the '/etc/ssh/sshd_config' file:
$ sudo sed -i 's/#PasswordAuthentication yes/PasswordAuthentication no/' /etc/ssh/sshd_config
```
And restart your robot to have it take effect

## Install a nginx proxy to access all services via SSL (and password)

All the (web) services are publicly accessible from the network. 

```
# Setup nginx config file
# Install nginx docker
# Remove access to all other ports (using firewall rules)
# Prevent additional networks to be added via USB?
```

## block all ports (except `SSH` and `HTTPS`) using the firewall

