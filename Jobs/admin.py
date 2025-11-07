from django.contrib import admin
from .models import User,Application,JobSeeker,Employer,SavedJobs,Openings,Notifications
# Register your models here.
admin.site.register(User)
admin.site.register(JobSeeker)
admin.site.register(Employer)
admin.site.register(Openings)
admin.site.register(SavedJobs)
admin.site.register(Application)
admin.site.register(Notifications)



