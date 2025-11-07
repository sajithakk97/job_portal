from django.shortcuts import render,redirect,get_object_or_404
from Jobs.models import User,Employer,Openings,Application,JobSeeker,Notifications
from django.core.paginator import Paginator
from Jobs.views import role_required
from django.contrib import messages
from django.db.models import Case, When, Value, IntegerField,Count
from django.db.models import Q
import matplotlib.pyplot as plt
import io
import urllib, base64
from django.utils.timezone import now
from datetime import timedelta
from django.db.models import Count
from django.db.models.functions import TruncMonth


@role_required('employer')
def EmployerDashboard(request):
    employer = get_object_or_404(Employer, user=request.user)
    total_jobs=Openings.objects.filter(employer=employer).count()
    active_jobs=Openings.objects.filter(employer=employer,status='active').count()
    total_applicants=Application.objects.filter(job__employer=employer).count()
    upcoming_interview=Application.objects.filter(job__employer=employer,status='shortlisted').count()
    hired = Application.objects.filter(job__employer=employer, status='Hired').count()
    recent_jobs = Openings.objects.filter(employer=employer).order_by('-posted_date')[:5]
    recent_applications = Application.objects.filter(job__employer=employer).select_related('seeker', 'job').order_by('-applied_date')[:5]
    

    # --- Applications Over Time (last 6 months) ---
    

    apps_over_time = (
        Application.objects.filter(job__employer=employer)
        .annotate(month=TruncMonth('applied_date'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )

    months = [a['month'].strftime('%b %Y') for a in apps_over_time]
    counts = [a['count'] for a in apps_over_time]

    # --- Matplotlib Chart ---
    plt.switch_backend('AGG')  # No display backend (for servers)
    plt.figure(figsize=(6, 3))
    plt.plot(months, counts, marker='o', color='blue')
    plt.title('Applications Over Time')
    plt.xlabel('Month')
    plt.ylabel('Number of Applications')
    plt.grid(True)
    plt.tight_layout()

    # --- Save Plot to Base64 ---
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    chart = base64.b64encode(image_png).decode('utf-8')
    plt.close()


    # --- Applicants per Job ---
    job_applicants = (
        Application.objects.filter(job__employer=employer)
        .values('job__title')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    job_titles = [j['job__title'] for j in job_applicants]
    applicants_counts = [j['count'] for j in job_applicants]

    # --- Create Matplotlib Bar Chart ---
    plt.switch_backend('AGG')
    plt.figure(figsize=(8, 4))
    plt.bar(job_titles, applicants_counts, color='skyblue', width=0.5)
    plt.title('Applicants per Job', fontsize=14, weight='bold')
    plt.xlabel('Job Title', fontsize=12)
    plt.ylabel('Number of Applicants', fontsize=12)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()

    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    chart_bar = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()


    # --- Job Activity Summary ---
    job_counts = (
        Openings.objects.filter(employer=employer)
        .values('status')
        .annotate(count=Count('id'))
    )

    labels = []
    sizes = []
    colors = []

    status_colors = {
        'active': 'green',
        'pending': 'orange',
        'expired': 'red',
        'rejected': 'gray'
    }

    for job in job_counts:
        labels.append(job['status'].capitalize())
        sizes.append(job['count'])
        colors.append(status_colors.get(job['status'], 'blue'))

    # If no jobs exist, add a placeholder
    if not labels:
        labels = ['No Jobs']
        sizes = [1]
        colors = ['lightgray']

    # --- Matplotlib Pie Chart ---
    plt.switch_backend('AGG')
    plt.figure(figsize=(5,5))
    plt.pie(
        sizes,
        labels=labels,
        autopct='%1.1f%%',
        startangle=140,
        colors=colors,
        textprops={'fontsize': 12}
    )
    plt.tight_layout()

    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    chart_pie = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()

    
    context = {
        'employer': employer,
        'total_jobs': total_jobs,
        'active_jobs': active_jobs,
        'total_applicants': total_applicants,
        'shortlisted': upcoming_interview,
        'hired': hired,
        'recent_jobs': recent_jobs,
        'recent_applications': recent_applications,
        'chart': chart,
        'chart_bar': chart_bar,
        'chart_pie': chart_pie,
        'employer': employer,
    }


    return render(request,'employeeapp/employer_dashboard.html',context)

@role_required('employer')
def CompanyProfile(request):
    employer = get_object_or_404(Employer, user=request.user)
    return render(request,"employeeapp/company.html",{"employer": employer})


@role_required('employer')
def PostJob(request):
    employer = get_object_or_404(Employer, user=request.user)
    if request.method=='POST':
        title = request.POST.get("title")
        description = request.POST.get("description")
        requirements = request.POST.get("requirements")
        salary = request.POST.get("salary")
        job_type = request.POST.get("job_type")
        job=Openings.objects.create(employer=employer,
                                    title=title,
                                    description=description,
                                    salary=salary if salary else None,
                                    requirements=requirements,
                                    job_type=job_type
                                    )
        job.save()
        messages.success(request, "Job posted successfully!")
        return redirect('employer_jobs')
    return render(request,'employeeapp/post_job.html',{'employer':employer})

@role_required('employer')
def ViewPostedJobs(request):
    employer = get_object_or_404(Employer, user=request.user)
    jobs = Openings.objects.filter(employer=employer).annotate(
        sort_order=Case(
            When(status__in=['expired', 'rejected'], then=Value(1)),
            default=Value(0),
            output_field=IntegerField(),
        )
    ).order_by('sort_order', '-posted_date')
    return render(request, "employeeapp/jobs_list.html", {"jobs": jobs})

@role_required('employer')
def Send_Message(request):
    employer = get_object_or_404(Employer, user=request.user)
    if request.method == "POST":
        username = request.POST.get('username')
        title = request.POST.get('title')
        content = request.POST.get('content')

        
        try:
            user = User.objects.get(username=username)
            if user.role != 'seeker':
                messages.error(request, 'User exists but is not a Job Seeker')
                return render(request, 'employeeapp/notification.html')
            
            job_seeker = JobSeeker.objects.get(user=user)
            data = Notifications.objects.create(
                user=job_seeker, 
                title=title,
                content=content,
                employer=employer
            )
            data.save()
            messages.success(request, 'Notification sent successfully!')
            return redirect('employer_dashboard')
            
        except User.DoesNotExist:
            messages.error(request, 'Username does not exist')
            return render(request, 'employeeapp/notification.html')
        except JobSeeker.DoesNotExist:
            messages.error(request, 'Job Seeker profile not found for this user')
            return render(request, 'employeeapp/notification.html')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return render(request, 'employeeapp/notification.html')

    return render(request, 'employeeapp/notification.html')

@role_required('employer')
def EditJob(request, id):
    employer = get_object_or_404(Employer, user=request.user)
    job = get_object_or_404(Openings, id=id, employer=employer)

    if job.status == 'rejected':
        messages.warning(request, "This job has been rejected and cannot be edited.")

    if request.method == "POST" and job.status != 'rejected':
        job.title = request.POST.get("title")
        job.description = request.POST.get("description")
        job.requirements = request.POST.get("requirements")
        job.salary = request.POST.get("salary")
        job.job_type = request.POST.get("job_type")
        job.save()
        messages.success(request, "Job updated successfully.")
        return redirect(ViewPostedJobs)

    return render(request, "employeeapp/edit_job.html", {"job": job, "employer": employer})



@role_required('employer')
def DeleteJob(request, id):
    employer = get_object_or_404(Employer, user=request.user)
    job = get_object_or_404(Openings, id=id, employer=employer)

    if request.method == "POST":
        job.delete()
        return redirect("employer_dashboard")
    return render(request, "employeeapp/confirm_delete.html", {"job": job})

@role_required('employer')
def ManageApplications(request):
    employer = get_object_or_404(Employer, user=request.user)
    query = request.GET.get("search", "")
    jobs = Openings.objects.filter(employer=employer).order_by('-posted_date').annotate(
        applicant_count=Count("application")
    )

    if query:
        jobs = jobs.filter(Q(title__icontains=query))
    paginator = Paginator(jobs,10) 
    page_number = request.GET.get("page")
    jobs_page = paginator.get_page(page_number)
    return render(request,"employeeapp/manage_applications.html",{"jobs": jobs_page, "query": query},)

@role_required('employer')
def JobApplicants(request, job_id):
    job = get_object_or_404(Openings, id=job_id, employer__user=request.user)
    query = request.GET.get("search", "")
    applicants = Application.objects.filter(job=job)
    if query:
        applicants = applicants.filter(
            seeker__user__first_name__icontains=query
        ) | applicants.filter(seeker__user__last_name__icontains=query)
    paginator = Paginator(applicants, 10)  # 5 per page
    page_number = request.GET.get("page")
    applicants_page = paginator.get_page(page_number)

    return render(request,"employeeapp/job_applicants.html",
        {"job": job, "applicants": applicants_page, "query": query},
    )

@role_required('employer')
def UpdateApplicationStatus(request,id):
    application = get_object_or_404(Application, id=id, job__employer__user=request.user)

    if request.method == 'POST':
        status = request.POST.get('status')
        if status in ['Accepted', 'Rejected', 'Shortlisted', 'Hired']:
            application.status = status
            application.save()

    return redirect('manage_applications')

@role_required('employer')
def SearchCandidate(request):
    seeker_data = JobSeeker.objects.all()
    data=''
    if request.method == 'POST':
        data = request.POST.get('search_data')
        if data:
            seeker_data = seeker_data.filter(
                Q(location__icontains=data) |
                Q(skills__icontains=data) |
                Q(education__icontains=data)
            )
    paginator = Paginator(seeker_data, 10)
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)

    context = {
        'users': seeker_data,
        'query': data,
    }
    return render(request, "employeeapp/jobseekers.html", context)

