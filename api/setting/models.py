from django.db.models import Min
from django.db import models

class Type_Document_Identification(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Type_Organization(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())
	
class Type_Regime(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())
	
class Type_Liability(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())
	
class Municipality(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().order_by('name').values())

class Type_Document(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Type_Worker(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Type_Contract(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Sub_Type_Worker(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"
	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Paymenth_Form(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"
	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Paymenth_Method(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_name(cls, _id):
		return cls.objects.get(id = _id).name

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().values())

class Unit_Measures(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().order_by('name').values())

class Bank(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
	    ids = (
	        cls.objects
	        .values('name')
	        .annotate(id_min=Min('id'))
	        .values_list('id_min', flat=True)
	    )

	    return list(
	        cls.objects
	        .filter(id__in=ids)
	        .order_by('name')
	        .values()
	    )

class Account_Type(models.Model):
	code = models.IntegerField()
	name = models.CharField(max_length = 250)

	def __str__(self):
		return f"{self.code} - {self.name}"

	@classmethod
	def get_object(cls):
		return list(cls.objects.all().order_by('name').values())
