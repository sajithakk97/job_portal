from django.urls import path
from . import views
urlpatterns=[
    path('dashboard',views.EmployerDashboard,name='employer_dashboard'),
    path('company',views.CompanyProfile,name='company_profile'),
    path('job/post',views.PostJob,name='post_job'),
    path('job/employer_jobs',views.ViewPostedJobs,name='employer_jobs'),
    path('job/employer_jobs/delete/<int:id>',views.DeleteJob,name='delete_job'),
    path('job/employer_jobs/edit/<int:id>',views.EditJob,name='edit_job'),
    path('manage_applications',views.ManageApplications,name='manage_applications'),
    path('application_status/<int:id>',views.UpdateApplicationStatus,name='application_status'),
    path('search_candidate',views.SearchCandidate,name='search_candidate'),
    path("job/<int:job_id>/applicants/", views.JobApplicants, name="job_applicants"),
    path("notification", views.Send_Message, name="notification"),


]