from django.shortcuts import render,redirect,get_object_or_404
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate,login as auth_login,logout as auth_logout
from .models import User,JobSeeker,Employer,SavedJobs,Application,Openings
from functools import wraps
from django.core.paginator import Paginator
from django.db.models import Q
from django.contrib import messages
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from django.db.models.functions import TruncMonth,TruncWeek
from django.db.models import Avg


# Create your views here.
def Index(request):
    return render(request,'index.html')

def Jobs(request):
    jobs = Openings.objects.exclude(status__in=['pending', 'rejected']).order_by('-posted_date')
    return render(request, 'job.html', {'jobs': jobs})

def Register(request):
    if request.method=='POST':
        username=request.POST.get('user_name')
        password1=request.POST.get('password1')
        password2=request.POST.get('password2')
        first_name=request.POST.get('first_name')
        last_name=request.POST.get('last_name')
        email=request.POST.get('email')
        role=request.POST.get('role')

        if password1 != password2:
            return HttpResponse("Passwords do not match")

        if User.objects.filter(username=username).exists():
            return HttpResponse("Username already exists")

        if User.objects.filter(email=email).exists():
            return HttpResponse("Email already exists")
        
        user=User.objects.create_user(username=username,
                                 first_name=first_name,
                                 last_name=last_name,
                                 email=email,
                                 password=password1,role=role)
        user.save()

        if role == 'seeker':
            JobSeeker.objects.create(user=user)
        elif role == 'employer':
            Employer.objects.create(user=user)
        
        message="Registered successfully "
        return redirect('login')
    return render(request,'register.html')

def Login(request):
    if request.method=='POST':
        username=request.POST.get('username')
        password=request.POST.get('password')
        user=authenticate(request,username=username,password=password)
        if user is not None:
            auth_login(request,user)
            if user.is_superuser or user.role=='admin':
                return redirect('dashboard')
            elif (user.role=='seeker'):
                return redirect('jobs')
            elif (user.role=='employer' ):
                try:
                    employer=Employer.objects.get(user=user)
                    if(employer.approved=='accepted'):
                        return redirect('employer_dashboard')
                    else:
                        return HttpResponse("EMployer not approved")
                
                except Employer.DoesNotExist:
                    return HttpResponse("User doesn't recognized")
        else:
            return HttpResponse('invalid username or paaswowrd')

    return render(request,'login.html')


def role_required(required_role):
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('index')
            if request.user.is_superuser and required_role == "admin":
                return view_func(request, *args, **kwargs)
            if request.user.role == required_role:
                return view_func(request, *args, **kwargs)
            return redirect('index')
        return wrapper
    return decorator


#---------------------admin-------------------
@role_required('admin')
def AdminDashboard(request):
    return render(request, 'admin.html')

def Dashboard(request):
    total_users = User.objects.count()
    total_seekers = User.objects.filter(role='seeker').count()
    total_employers = User.objects.filter(role='employer').count()
    total_jobs = Openings.objects.count()
    total_applications = Application.objects.count()
    recent_jobs = Openings.objects.order_by('-posted_date')[:5]
    recent_applications = Application.objects.select_related('job', 'seeker').order_by('-applied_date')[:5]
    last_7_days = timezone.now() - timedelta(days=7)
    applications_over_time = (
        Application.objects.filter(applied_date__gte=last_7_days)
        .extra({'day': "date(applied_date)"})
        .values('day')
        .annotate(count=Count('id'))
        .order_by('day')
    )
    #monthly status chart
    now = timezone.now()
    month_start = now.replace(day=1)
    status_counts = (
        Application.objects.filter(applied_date__gte=month_start)
        .values('status')
        .annotate(count=Count('id'))
    )

    status_labels = [s['status'] for s in status_counts]
    status_values = [s['count'] for s in status_counts]

    context = {
        'total_users': total_users,
        'total_seekers': total_seekers,
        'total_employers': total_employers,
        'total_jobs': total_jobs,
        'total_applications': total_applications,
        'recent_jobs': recent_jobs,
        'recent_applications':recent_applications,
        'applications_over_time': applications_over_time,
        'status_labels':status_labels,
        'status_values':status_values
    }

    return render(request,'dashboard.html',context)



@role_required('admin')
def ApproveEmployer(request):
    query = request.GET.get('search', '')  
    employers_list = Employer.objects.all()

    if query:
        employers_list = employers_list.filter(
            Q(company_name__icontains=query) |
            Q(user__username__icontains=query)
        )

    paginator = Paginator(employers_list, 10) 
    page_number = request.GET.get('page')
    employers = paginator.get_page(page_number)

    msg = None
    if not employers_list.exists():
        msg = "No records yet"

    context = {'employers': employers, 'msg': msg, 'query': query}
    return render(request, 'employer.html', context)


@role_required('admin')
def Set_status(request, id):
    employer = get_object_or_404(Employer, id=id)
    if request.method == 'POST':
        status = request.POST.get('status')
        if status == 'Accept':
            employer.approved = 'accepted'
        elif status == 'Reject':
            employer.approved = 'rejected'
        employer.save()
    return redirect('manage_employer')

@role_required('admin')
def ManageUsers(request):
    query = request.GET.get('search', '')  # get search value
    user_list = User.objects.all().order_by('-id')

    if query:
        user_list = user_list.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query) |
            Q(role__icontains=query)
        )

    paginator = Paginator(user_list, 10)  
    page_number = request.GET.get('page')
    users = paginator.get_page(page_number)

    return render(request, 'users.html', {
        'users': users,
        'search': query
    })



@role_required('admin')
def EditUsers(request, id):
    user = get_object_or_404(User, id=id)
    if request.method == "POST":
        user.username = request.POST.get('username')
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.role = request.POST.get('role')
        user.save()
        return redirect('users') 

    return render(request, 'edit_user.html', {'user': user})

@role_required('admin')
def DeleteUsers(request,id):
    user=User.objects.get(id=id)
    print(user)
    user.delete()
    return redirect('users')


@role_required('admin')
def CreateUsers(request):
    if request.method == 'POST':
        username = request.POST.get('user_name')
        password = request.POST.get('password1')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        role = request.POST.get('role')

        if not password:
            return HttpResponse("Password is required")

        if User.objects.filter(username=username).exists():
            return HttpResponse("Username already exists")

        if User.objects.filter(email=email).exists():
            return HttpResponse("Email already exists")
        user = User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            email=email,
            password=password,  
            role=role
        )

        if role == 'seeker':
            JobSeeker.objects.create(user=user)
        elif role == 'employer':
            Employer.objects.create(user=user, approved="pending")

        return redirect('users')

    return render(request, 'create_users.html')

def get_user_profile(user):
    if user.role == 'employer':
        return get_object_or_404(Employer, user=user)
    elif user.role == 'seeker':
        return get_object_or_404(JobSeeker, user=user)
    return None



@role_required('admin')
def UserDetails(request,id):
    user=get_object_or_404(User,id=id)
    data=get_user_profile(user)
    return render(request,'user_details.html',{'user':user,'data':data})

@login_required
def Logout(request):
    auth_logout(request)
    return redirect('login')


@login_required
def Profile(request):
    user=request.user
    data=get_user_profile(user)
    return render(request,'profile.html',{'user':request.user,'data':data})
    

@login_required
def EditProfile(request):
    user = request.user
    data=get_user_profile(user)
    if request.method == 'POST':
        user.username = request.POST.get('user_name')
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        if user.role == 'seeker':
            data.experience=request.POST.get('experience')
            data.skills=request.POST.get('skills')
            data.education=request.POST.get('education')
            data.location=request.POST.get('location')
            resume=request.FILES.get('resume')
            if resume:
                data.resume=resume
            photo=request.FILES.get('profile_image')
            if photo:
                data.photo=photo
            data.save()
        if user.role=='employer':
            data.company_name = request.POST.get("company_name")
            data.industry = request.POST.get("industry")
            data.website = request.POST.get("website")
            data.location = request.POST.get("location")
            data.company_description = request.POST.get("company_description")
            data.phone_number = request.POST.get("phone_number")

            # handle logo upload
            if "logo" in request.FILES:
                data.logo = request.FILES["logo"]
            data.save()
        user.save()
        return redirect('profile')
        
    return render(request, 'editprofile.html', {'user': user,'data':data})


@role_required('admin')
def MonitorJobs(request):
    search = request.GET.get("search", "")
    jobs = Openings.objects.all()

    if search:
        jobs = jobs.filter(
            title__icontains=search
        ) | jobs.filter(
            employer__company_name__icontains=search
        ) | jobs.filter(
            status__icontains=search
        )

    # Job statistics
    total_jobs = jobs.count()
    active_jobs = jobs.filter(status="active").count()
    pending_jobs = jobs.filter(status="pending").count()
    expired_jobs = jobs.filter(status="expired").count()
    rejected_jobs = jobs.filter(status="rejected").count() if "rejected" in dict(Openings.JOB_STATUS_CHOICES) else 0

    # Applications count per job
    jobs = jobs.annotate(app_count=Count("application"))

    # ✅ Use paginator on jobs
    paginator = Paginator(jobs, 10)  
    page_number = request.GET.get("page")
    jobs_page = paginator.get_page(page_number)

    return render(request, "monitor_jobs.html", {
        "jobs": jobs_page,  
        "search": search,    
        "total_jobs": total_jobs,
        "active_jobs": active_jobs,
        "pending_jobs": pending_jobs,
        "expired_jobs": expired_jobs,
        "rejected_jobs": rejected_jobs,
        "paginator": paginator,
        "page_obj": jobs_page,
    })


@role_required('admin')
def JobApplications(request, job_id):
    job = get_object_or_404(Openings, id=job_id)
    applications = Application.objects.filter(job=job)
    if request.method=='GET':
        query=request.GET.get('search')
        if query:
            applications = applications.filter(
            Q(status__icontains=query) |
            Q(seeker__user__first_name__icontains=query) |
            Q(seeker__user__last_name__icontains=query)
        )
    paginator=Paginator(applications,10)
    page_number=request.GET.get("page")
    application_page=paginator.get_page(page_number)
    context={"job": job,
            "applications": application_page,  # pass paginated queryset
            "search": query,
            }
    return render(request, "job_applications.html", context)


@role_required('admin')   # or 'employer' depending on your requirement
def EditJob(request, job_id):
    job = get_object_or_404(Openings, id=job_id)

    if request.method == "POST":
        job.title = request.POST.get("title")
        job.description = request.POST.get("description")
        job.requirements = request.POST.get("requirements")
        job.salary = request.POST.get("salary")
        job.job_type = request.POST.get("job_type")
        job.status = request.POST.get("status")
        job.save()
        return redirect("monitor_jobs")

    return render(request, "edit_job.html", {"job": job})

@login_required
def DeleteJob(request, job_id):
    job = get_object_or_404(Openings, id=job_id)
    job.delete()
    return redirect('monitor_jobs')

from .models import Employer, Openings

@role_required('admin')
def CreateJob(request):
    employers = Employer.objects.all()  # fetch all employers
    
    if request.method == 'POST':
        employer_id = request.POST.get('employer')
        employer = Employer.objects.get(id=employer_id)

        title = request.POST.get('title')
        description = request.POST.get('description')
        requirements = request.POST.get('requirements')
        salary = request.POST.get('salary')
        job_type = request.POST.get('job_type')
        status = request.POST.get('status')

        Openings.objects.create(
            employer=employer,
            title=title,
            description=description,
            requirements=requirements,
            salary=salary,
            job_type=job_type,
            status=status,
        )
        return redirect('monitor_jobs')

    return render(request, "create_job.html", {
        "employers": employers,
        "openings": Openings  
    })

@role_required('admin')
def UpdateJobStatus(request, job_id):
    job = get_object_or_404(Openings, id=job_id)

    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in dict(Openings.JOB_STATUS_CHOICES).keys():
            job.status = new_status
            job.save()
            messages.success(request, f"Job '{job.title}' status updated to {new_status}.")
            return redirect("monitor_jobs")
        else:
            messages.error(request, "Invalid status selected.")

    return render(request, "update_job_status.html", {"job": job})

@role_required('admin')
def JobDetails(request, job_id):
    job = get_object_or_404(Openings, id=job_id)
    applications_count = Application.objects.filter(job=job).count()
    return render(request, "job_details.html", {
        "job": job,
        "applications_count": applications_count
    })


# views.py
from django.shortcuts import render
from django.db.models import Count, Sum
from .models import Openings, Application, Employer

from django.db.models import Count, Q, Sum
from django.shortcuts import render
from .models import Openings, Application, Employer
from django.db.models import Count
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from .models import Openings, Application, Employer, JobSeeker

from django.db.models import Count, F
from django.db.models.functions import TruncMonth, TruncWeek
from django.shortcuts import render
from .models import Openings, Application
@role_required("admin")

def Report(request):
    # Total job postings
    total_jobs = Openings.objects.count()

    # Jobs per week
    jobs_per_week_qs = (
        Openings.objects
        .annotate(week=TruncWeek('posted_date'))
        .values('week')
        .annotate(total=Count('id'))
        .order_by('week')
    )
    jobs_per_week = [
        {'week': j['week'].strftime("%b %d, %Y") if j['week'] else '', 'total': j['total']}
        for j in jobs_per_week_qs
    ]

    # Top 3 industries
    top_industries = (
        Openings.objects
        .values('employer__industry')
        .annotate(total=Count('id'))
        .order_by('-total')[:3]
    )

    # Jobs pending admin approval
    pending_jobs = Openings.objects.filter(status='pending').count()

    # Jobs per month
    jobs_per_month_qs = (
        Openings.objects
        .annotate(month=TruncMonth("posted_date"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )
    jobs_per_month = [
        {"month": j["month"].strftime("%b %Y") if j["month"] else "", "total": j["total"]}
        for j in jobs_per_month_qs
    ]
    jobs_months = [j["month"] for j in jobs_per_month]
    jobs_counts = [j["total"] for j in jobs_per_month]

    # Job status distribution
    job_status_qs = Openings.objects.values("status").annotate(total=Count("id"))
    job_status_labels = [j["status"] for j in job_status_qs]
    job_status_counts = [j["total"] for j in job_status_qs]

    #APPLICATION ANALYTICS
    total_applications=Application.objects.count()

    #  Applications per job
    applications_per_job_qs = (
        Application.objects
        .values('job__title')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    #Average applications per job
    average_applications = applications_per_job_qs.aggregate(avg=Avg('count'))['avg'] or 0
    average_applications = round(average_applications, 2)  # 2 decimal places

    applications_per_job_labels = [a['job__title'] for a in applications_per_job_qs]
    applications_per_job_counts = [a['count'] for a in applications_per_job_qs]


    # Applications trend over time
    applications_trend_qs = (
        Application.objects
        .annotate(month=TruncMonth('applied_date'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    applications_trend_labels = [
        x['month'].strftime("%b %Y") if x['month'] else ''
        for x in applications_trend_qs
    ]
    applications_trend_counts = [x['count'] for x in applications_trend_qs]

    Applications_per_category=(Application.objects
    .values('job__employer__industry')
    .annotate(total=Count('id')).order_by('total'))

    applications_per_category_labels = [a['job__employer__industry'] for a in Applications_per_category]
    applications_per_category_counts = [a['total'] for a in Applications_per_category]

     # Top 5 companies with most job postings
    top_companies = (
        Openings.objects
        .values('employer__company_name')
        .annotate(total=Count('id'))
        .order_by('-total')[:5]
    )

    #toatl employers and total applications
    total_jobs = User.objects.filter(role='employer').count()
    total_users = User.objects.count()
    total_seekers = User.objects.filter(role='seeker').count()
    total_employers = Employer.objects.count()
    pending_employers = Employer.objects.filter(approved='pending').count()
    approved_employers = Employer.objects.filter(approved='accepted').count()
    total_jobs = Openings.objects.count()
    active_jobs = Openings.objects.filter(status='active').count()
    pending_jobs = Openings.objects.filter(status='pending').count()
    expired_jobs = Openings.objects.filter(status='expired').count()
    rejected_jobs = Openings.objects.filter(status='rejected').count()
    recent_jobs = Openings.objects.select_related('employer').order_by('-posted_date')[:5]
    
    employer_status=(Employer.objects.values('approved').annotate(count=Count('id')))
    employer_status_labels=[a['approved']for a in employer_status]
    employer_status_counts=[a['count'] for a in employer_status]

    return render(request, "report.html", {
        "total_jobs": total_jobs,
        'active_jobs':active_jobs,
        'expired_jobs':expired_jobs,
        'rejected_jobs':rejected_jobs,
        'recent_jobs':recent_jobs,
        "top_companies": top_companies,
        "top_industries": top_industries,
        "pending_jobs": pending_jobs,
        "jobs_per_week": jobs_per_week,
        "jobs_per_month": jobs_per_month,
        "jobs_months": jobs_months,
        "jobs_counts": jobs_counts,
        "job_status_labels": job_status_labels,
        "job_status_counts": job_status_counts,
        "applications_per_job_labels": applications_per_job_labels,
        "applications_per_job_counts": applications_per_job_counts,
        "applications_trend_labels": applications_trend_labels,
        "applications_trend_counts": applications_trend_counts,
        'applications_per_category_labels':applications_per_category_labels,
        'applications_per_category_counts':applications_per_category_counts,
        'average_applications':average_applications,
        'total_applications':total_applications,
        'total_employers':total_employers,
        'pending_employers':pending_employers,
        'approved_employers': approved_employers,
        'employer_status_labels':employer_status_labels,
        'employer_status_counts':employer_status_counts,
    })




# views.py
from django.shortcuts import render
from django.db.models import Count, Avg, F, ExpressionWrapper, DurationField
from django.db.models.functions import TruncMonth, TruncWeek
from datetime import date
from .models import Openings






########password reset
######### forgot password
###user consent when update others data
#### report and analytics