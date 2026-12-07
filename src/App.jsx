import { useState, useEffect } from 'react';
import Login from './pages/Login';
import ProjectsPage from './pages/ProjectsPage';
import NewProjectInfo from './pages/NewProjectInfo';
import ProjectDetail from './pages/ProjectDetail';
import WorkflowLayout from './pages/WorkflowLayout';
import AllReports from './pages/AllReports';
import { getProjects, createProject, deleteProject } from './api';
import './App.css';

export default function App() {
  const [isLoggedIn, setIsLoggedIn]     = useState(false);
  const [screen, setScreen]             = useState('projects');
  const [projects, setProjects]         = useState([]);
  const [currentProject, setCurrentProject] = useState(null);
  const [workflowStep, setWorkflowStep] = useState(1);
  const [loading, setLoading]           = useState(false);
  const [appError, setAppError]         = useState('');

  // Load projects from MongoDB on mount
  useEffect(() => {
    if (isLoggedIn) fetchProjects();
  }, [isLoggedIn]);

  const fetchProjects = async () => {
    try {
      const data = await getProjects();
      setProjects(data);
      setAppError('');
    } catch (err) {
      setAppError(err.response?.data?.detail || err.message || 'Could not load projects from the API.');
    }
  };

  const handleCreateProject = async (info) => {
    setLoading(true);
    setAppError('');
    try {
      const proj = await createProject(info);
      setProjects(prev => [proj, ...prev]);
      setCurrentProject(proj);
      setWorkflowStep(1);
      setScreen('workflow');
    } catch (err) {
      setAppError(err.response?.data?.detail || err.message || 'Could not create the project. Check the API connection and try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteProject = async (id) => {
    try {
      await deleteProject(id);
      setProjects(prev => prev.filter(p => (p._id || p.id) !== id));
      setAppError('');
    } catch (err) {
      setAppError(err.response?.data?.detail || err.message || 'Could not delete the project.');
    }
  };

  const handleUpdateProject = (updated) => {
    setCurrentProject(updated);
    setProjects(prev => prev.map(p => (p._id || p.id) === (updated._id || updated.id) ? updated : p));
  };

  if (!isLoggedIn) return <Login onLogin={() => setIsLoggedIn(true)} />;

  if (screen === 'projects') return (
    <ProjectsPage
      projects={projects}
      apiError={appError}
      onDismissError={() => setAppError('')}
      onNewProject={() => setScreen('newproject')}
      onOpenProject={p => { setCurrentProject(p); setScreen('detail'); }}
      onViewReports={() => setScreen('allreports')}
      onLogout={() => setIsLoggedIn(false)}
      onDeleteProject={handleDeleteProject}
    />
  );

  if (screen === 'newproject') return (
    <NewProjectInfo onBack={() => { setAppError(''); setScreen('projects'); }} onCreate={handleCreateProject} loading={loading} apiError={appError} />
  );

  if (screen === 'detail') return (
    <ProjectDetail
      project={currentProject}
      onBack={() => setScreen('projects')}
      onContinue={(targetStep) => {
        if (!currentProject) return;
        const resolved = currentProject.jobId || !currentProject.latestJobId
          ? currentProject
          : { ...currentProject, jobId: currentProject.latestJobId };
        setCurrentProject(resolved);
        const hasImages = (resolved.thermalImages?.length || 0) > 0 || (resolved.rgbImages?.length || 0) > 0;
        setWorkflowStep(typeof targetStep === 'number' ? targetStep : (hasImages && resolved.jobId ? 2 : 1));
        setScreen('workflow');
      }}
    />
  );

  if (screen === 'allreports') return (
    <AllReports projects={projects} onBack={() => setScreen('projects')} />
  );

  if (screen === 'workflow') return (
    <WorkflowLayout
      project={currentProject}
      step={workflowStep}
      onStepChange={setWorkflowStep}
      onUpdateProject={handleUpdateProject}
      onBackToProjects={() => { setScreen('projects'); fetchProjects(); }}
    />
  );

  return null;
}
