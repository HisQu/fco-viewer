// Stand-in for DMW frontend/src/projects/projectContext.ts: no project menu; views pass their project.
export function useProjects(): { readonly selectedProjectId: string | null } {
  return { selectedProjectId: null };
}
