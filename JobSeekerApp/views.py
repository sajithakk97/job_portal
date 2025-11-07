from django.shortcuts import render,get_object_or_404,redirect
from django.http import HttpResponse
from Jobs.models import User,Openings,JobSeeker,Application,SavedJobs,Notifications
from django.contrib.auth.decorators import login_required
from Jobs.views import role_required
from django.contrib import messages

from django.core.paginator import Paginator
from django.utils import timezone
from datetime import timedelta
# Create your views here.

@role_required('seeker')
def View_openings(request):
    seeker = JobSeeker.objects.get(user=request.user)
    jobs = Openings.objects.exclude(status__in=['pending', 'rejected']).order_by('-posted_date')

    # Search filters
    title_query = request.GET.get('title', '')
    location_query = request.GET.get('location', '')

    if title_query:
        jobs = jobs.filter(title__icontains=title_query)
    if location_query:
        jobs = jobs.filter(employer__location__icontains=location_query)

    # Saved and applied jobs
    saved_jobs = list(SavedJobs.objects.filter(seeker=seeker).values_list('job_id', flat=True))
    applied_jobs = list(Application.objects.filter(seeker=seeker).values_list('job_id', flat=True))

    # Recommended jobs based on skills
    seeker_skills = [s.strip().lower() for s in seeker.skills.split(',')] if seeker.skills else []
    recommended_jobs = []
    for job in jobs:
        job_requirements = job.requirements.lower() if job.requirements else ''
        match_score = sum(skill in job_requirements for skill in seeker_skills)
        if match_score > 0:
            job.recommendation = 'Recommended'
            recommended_jobs.append((job, match_score))
    recommended_jobs.sort(key=lambda x: x[1], reverse=True)
    recommended_jobs = [job for job, _ in recommended_jobs]

    # New jobs (posted last 7 days)
    seven_days_ago = timezone.now() - timedelta(days=7)
    new_jobs = jobs.filter(posted_date__gte=seven_days_ago).exclude(id__in=[j.id for j in recommended_jobs])
    for job in new_jobs:
        job.recommendation = 'New'

    # Other jobs
    displayed_ids = [job.id for job in recommended_jobs] + list(new_jobs.values_list('id', flat=True))
    other_jobs = jobs.exclude(id__in=displayed_ids)
    for job in other_jobs:
        job.recommendation = ''

    # Combine jobs
    final_jobs = list(recommended_jobs) + list(new_jobs) + list(other_jobs)

    # Pagination
    paginator = Paginator(final_jobs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'saved_job_ids': saved_jobs,
        'applied_job_ids': applied_jobs,
        'title_query': title_query,
        'location_query': location_query,
    }
    return render(request, 'Jobseekerapp/jobs.html', context)

@role_required('seeker')
def ApplyJob(request, id):
    job = get_object_or_404(Openings, id=id)
    seeker = JobSeeker.objects.get(user=request.user)
    if request.method == 'POST':
        if Application.objects.filter(job=job, seeker=seeker).exists():
            messages.warning(request, "You have already applied for this job.")
            return redirect('View_openings')
        Application.objects.create(job=job, seeker=seeker)
        messages.success(request, "Application submitted successfully!")
        SavedJobs.objects.filter(job=job, seeker=seeker).delete()
        return redirect('saved_jobs')

    return redirect(View_openings)


@role_required('seeker')
def SaveJobs(request, id):
    job = get_object_or_404(Openings, id=id)
    seeker = JobSeeker.objects.get(user=request.user)
    if Application.objects.filter(job=job, seeker=seeker).exists():
        messages.warning(request, "You have already applied for this job — cannot save again.")
        return redirect('View_openings')

    if SavedJobs.objects.filter(job=job, seeker=seeker).exists():
        messages.warning(request, "You have already saved this job.")
        return redirect('View_openings')

    SavedJobs.objects.create(job=job, seeker=seeker)
    messages.success(request, "Job saved successfully!")
    return redirect(View_openings)



@role_required('seeker')
def ViewSavedJobs(request):
    seeker = get_object_or_404(JobSeeker, user=request.user) 
    saved_job = SavedJobs.objects.filter(seeker=seeker).order_by('-saved_date')   
    return render(request, 'Jobseekerapp/saved_jobs.html', {'jobs': saved_job})


@role_required('seeker')
def AppliedJobs(request):
    seeker=get_object_or_404(JobSeeker,user=request.user)
    jobs=Application.objects.filter(seeker=seeker).order_by('-applied_date')
    return render(request,'Jobseekerapp/applied_jobs.html',{'jobs':jobs})
   
def Recieve_Notifications(request):
    seeker=get_object_or_404(JobSeeker,user=request.user)
    msgs=Notifications.objects.filter(user=seeker)
    return render(request,'Jobseekerapp/notification.html',{'msgs':msgs})



    
