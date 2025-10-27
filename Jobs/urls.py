from django.urls import path
from . import views
urlpatterns=[
    path('',views.Index,name='index'),
    path('job',views.Jobs,name='job'),
    path('register',views.Register,name='register'),
    path('login',views.Login,name='login'),
    path('logout',views.Logout,name='logout'),
    path('admin_home',views.AdminDashboard,name='admin'),
    path('dashboard',views.Dashboard,name='dashboard'),
    path('ApproveEmployer',views.ApproveEmployer,name='manage_employer'),
    path('employer/<int:id>/status',views.Set_status,name='set_status'),
    path('users',views.ManageUsers,name='users'),
    path('user/<int:id>/edit',views.EditUsers,name='edit_users'),
    path('user/<int:id>/delete',views.DeleteUsers,name='delete_users'),
    path('user/new',views.CreateUsers,name='create_users'),
    path('user/<int:id>/details',views.UserDetails,name='user_details'),
    path('profile',views.Profile,name='profile'),
    path('profile/edit',views.EditProfile,name='edit_profile'),
    path('jobs/view',views.MonitorJobs,name='monitor_jobs'),
    path('edit_jobs_monitor/<int:job_id>',views.EditJob,name='edit_jobs'),
    path('jobs/delete/<int:job_id>',views.DeleteJob,name='delete_jobs'),
    path('jobs/create/',views.CreateJob,name='create_jobs'),
    path('jobs/update_job_status/<int:job_id>',views.UpdateJobStatus,name='update_job_status'),
    path("job-details/<int:job_id>/", views.JobDetails, name="job_details"),
    path("job-applications/<int:job_id>/", views.JobApplications, name="job_applications"),

    path("admin1/reports/", views.Report, name="report"),



]