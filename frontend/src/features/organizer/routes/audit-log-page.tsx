import { useParams, useSearchParams } from "react-router-dom";

import { useOrganizationsAuditLogList } from "@/api/generated/organizations/organizations";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { PaginationControls } from "@/features/organizer/components/pagination-controls";

const PAGE_SIZE = 20;

function describeAction(action: string): string {
  return action.replace(/_/g, " ").replace(/\./g, " \u2192 ");
}

export function AuditLogPage() {
  const { organizationId } = useParams<{ organizationId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const page = Number(searchParams.get("page") ?? "1");

  const auditLog = useOrganizationsAuditLogList(organizationId!, { page, page_size: PAGE_SIZE });

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="font-display text-2xl font-semibold">Audit log</h1>
        <p className="text-muted-foreground">
          Who did what in this organization: event changes, discount codes, and team membership.
        </p>
      </div>

      {auditLog.isLoading && <p className="text-muted-foreground">Loading audit log…</p>}
      {auditLog.isError && (
        <p className="text-destructive">Could not load the audit log. Try again shortly.</p>
      )}
      {auditLog.data && auditLog.data.results.length === 0 && (
        <p className="text-muted-foreground">No actions recorded yet.</p>
      )}

      {auditLog.data && auditLog.data.results.length > 0 && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>When</TableHead>
                <TableHead>Who</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Target</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {auditLog.data.results.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="whitespace-nowrap text-sm text-muted-foreground">
                    {new Date(entry.created_at).toLocaleString()}
                  </TableCell>
                  <TableCell>{entry.actor_email}</TableCell>
                  <TableCell>
                    <Badge variant="outline">{describeAction(entry.action)}</Badge>
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {entry.target_type ? `${entry.target_type}:${entry.target_id}` : "—"}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <PaginationControls
            page={page}
            pageSize={PAGE_SIZE}
            count={auditLog.data.count}
            onPageChange={(nextPage) => {
              const next = new URLSearchParams(searchParams);
              next.set("page", String(nextPage));
              setSearchParams(next);
            }}
          />
        </>
      )}
    </div>
  );
}
