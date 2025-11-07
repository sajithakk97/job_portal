from django.db import models
from django.contrib.auth.models import AbstractUser
from django.conf import settings
# Create your models here.
class User(AbstractUser):
    ROLE_CHOICES=(('seeker','job_seeker'),
                  ('employer','Employer'),
                  ('admin','Admin'),
                  )
    role=models.CharField(choices=ROLE_CHOICES,max_length=20)
    def __str__(self):
        return f'{self.username} ({self.role})'
    
class JobSeeker(models.Model):
    user=models.OneToOneField(User,on_delete=models.CASCADE,primary_key=True)
    photo=models.ImageField(upload_to='profile/',null=True,blank=True)
    education=models.CharField(max_length=250,null=True,blank=True)
    skills=models.TextField(null=True,blank=True)
    experience=models.IntegerField(null=True,blank=True)
    resume=models.FileField(upload_to='resumes/',null=True,blank=True)
    location=models.CharField(max_length=100,null=True,blank=True)
    phone_number = models.CharField(max_length=15, null=True, blank=True,help_text="Include country code, e.g. +9715xxxxxxx")

    def __str__(self):
        return self.user.username
    
class Employer(models.Model):
    APPROVAL_CHOICES = (
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )
    CATEGORY_CHOICES = [
        ('IT', 'IT'),
        ('Healthcare', 'Healthcare'),
        ('Finance', 'Finance'),
        ('Education', 'Education'),
        ('Engineering', 'Engineering'),
        ('Other', 'Other'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="employer")
    company_name = models.CharField(max_length=250, blank=True, null=True)
    industry = models.CharField(max_length=100, blank=True, null=True,choices=CATEGORY_CHOICES)
    website = models.URLField(blank=True, null=True)
    company_description = models.TextField(null=True, blank=True)
    location = models.CharField(max_length=250, null=True, blank=True)
    approved = models.CharField(
        max_length=20,
        choices=APPROVAL_CHOICES,
        default="pending"   
    )
    phone_number = models.CharField(   
        max_length=15, 
        null=True, 
        blank=True,
        help_text="Include country code, e.g. +9715xxxxxxx"
    )
    logo = models.ImageField(upload_to="company_logos/", null=True, blank=True) 

    created_at = models.DateTimeField(auto_now_add=True)  
    updated_at = models.DateTimeField(auto_now=True)      

    def __str__(self):
        return self.company_name or self.user.username

    
class Openings(models.Model):
    JOB_TYPE_CHOICES=(('Full-Time','Full-TIme'),
                      ('Part-Time','Part-Time'),
                      ('Contract','Contract'),
                      ('Internship','Internship'))
    JOB_STATUS_CHOICES=(('pending','pending'),
                        ('active','active'),
                        ('expired','expired'),
                        ('rejected','rejected'))
    employer=models.ForeignKey(Employer,on_delete=models.CASCADE)
    title=models.CharField(max_length=250)
    description=models.TextField(blank=True, null=True)
    requirements=models.TextField(blank=True, null=True)
    salary=models.DecimalField(max_digits=10,decimal_places=2,blank=True, null=True)
    job_type=models.CharField(max_length=100,choices=JOB_TYPE_CHOICES,blank=True, null=True)
    status=models.CharField(max_length=100,choices=JOB_STATUS_CHOICES,default='pending')
    posted_date = models.DateTimeField(auto_now_add=True, null=True, blank=True)

    def __str__(self):
        return self.title
    
class Application(models.Model):
    APPLICATION_STATUS_CHOICES=(('Applied','Applied'),
                                ('Shortlisted','Shortlisted'),
                                ('Rejected','Rejected'),
                                ('Hired','Hired'))
    job=models.ForeignKey(Openings,on_delete=models.CASCADE)
    seeker=models.ForeignKey(JobSeeker,on_delete=models.CASCADE)
    status=models.CharField(max_length=100,choices=APPLICATION_STATUS_CHOICES,default='Applied')
    applied_date=models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.seeker.user.username
    
class SavedJobs(models.Model):
    seeker = models.ForeignKey(JobSeeker, on_delete=models.CASCADE)
    job = models.ForeignKey(Openings, on_delete=models.CASCADE)
    saved_date = models.DateTimeField(auto_now_add=True)

    #class Meta:
     #   unique_together = ('seeker', 'job')

    def __str__(self):
        return f"{self.seeker.user.username} saved {self.job.title}"

class SearchHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    keyword = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.keyword}"
    
class Notifications(models.Model):
    user=models.ForeignKey(JobSeeker,on_delete=models.CASCADE)
    title=models.TextField()
    content=models.TextField()
    employer=models.ForeignKey(Employer,on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.title} for {self.user.user.username}"