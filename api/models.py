from ast import arguments
from django.db import models
import string
import random


def generate_unique_code():

    length = 6

    while True:
        code = ''.join(random.choices(string.ascii_uppercase, k=length))
        if (Room.objects.filter(code=code).count() == 0):
            break

    return code

# Create your models here.


class Room(models.Model):
    code = models.CharField(
        max_length=8, default=generate_unique_code, unique=True)
    host = models.CharField(max_length=50, unique=True)
    guest_can_pause = models.BooleanField(null=False, default=False)
    votes_to_skip = models.IntegerField(null=False, default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    current_song = models.CharField(max_length=50, null=True)

class Tool(models.Model):
    name=models.CharField(max_length=50,null=True)
    description=models.CharField(max_length=200,null=True)
    arguments_length=models.IntegerField(null=True)
    def __str__(self):
        return "%s-%s" %(self.name,self.description)

class ToolArgument(models.Model):
    types=(
        ('text','text'),
        ('date','date'),
        ('number','number')
    )
    tool=models.ForeignKey(
        Tool,null=True,on_delete=models.CASCADE
    )
    args_seq=models.IntegerField(null=True)
    args_name=models.CharField(max_length=20,null=True)
    args_type=models.CharField(max_length=10,null=True,choices=types)
    args_description=models.CharField(max_length=50,null=True,blank=True)
    args_default_value=models.CharField(max_length=20,null=True,blank=True)

    def __str__(self):
        return "%s-%s-%s" %(self.tool.name,self.args_seq,self.args_name)
