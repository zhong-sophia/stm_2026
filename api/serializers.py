from django.db.models import fields
from rest_framework import serializers
from .models import Room, Tool, ToolArgument

class ToolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tool
        fields=('id','name','description','arguments_length')

class ToolArgumentSerializer(serializers.ModelSerializer):
    class Meta:
        model=ToolArgument
        fields=('id','tool_id','args_seq','args_name','args_type','args_default_value')

class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ('id', 'code', 'host', 'guest_can_pause',
                  'votes_to_skip', 'created_at')


class CreateRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ('guest_can_pause', 'votes_to_skip')


class UpdateRoomSerializer(serializers.ModelSerializer):
    code = serializers.CharField(validators=[])

    class Meta:
        model = Room
        fields = ('guest_can_pause', 'votes_to_skip', 'code')
