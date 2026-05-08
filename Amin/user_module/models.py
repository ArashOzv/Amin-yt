from django.db import models
from django.contrib.auth.models import AbstractUser


# Create your models here.
class CustomUser(AbstractUser): 
    phone_number = models.CharField(max_length=11, unique=True, verbose_name="شماره تلفن", null=True, blank=True)

    bale_id = models.CharField(max_length=150, verbose_name='آیدی بله', default='')
    
