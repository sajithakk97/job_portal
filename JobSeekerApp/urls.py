from django.urls import path
from . import views
urlpatterns=[
    path('jobs',views.View_openings,name='jobs'),
    path('jobs/<int:id>/apply',views.ApplyJob,name='apply_job'),
    path('jobs/<int:id>/save',views.SaveJobs,name='save_jobs'),
    path('jobs/saved',views.ViewSavedJobs,name='saved_jobs'),
    path('jobs/applied',views.AppliedJobs,name='applied_jobs'),
    path('jobs/receive_notifications',views.Recieve_Notifications,name='receive_notifications'),


    




]