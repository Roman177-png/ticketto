import { useQueryClient } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useParams, useSearchParams } from "react-router-dom";
import { toast } from "sonner";

import {
  getOrganizationsInvitationsListQueryKey,
  getOrganizationsMembersListQueryKey,
  useOrganizationsInvitationsDestroy,
  useOrganizationsInvitationsList,
  useOrganizationsMembersDestroy,
  useOrganizationsMembersList,
  useOrganizationsMembersPartialUpdate,
} from "@/api/generated/organizations/organizations";
import type { RoleEnum } from "@/api/generated/models";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { InviteMemberDialog } from "@/features/organizer/components/invite-member-dialog";
import { PaginationControls } from "@/features/organizer/components/pagination-controls";

const PAGE_SIZE = 10;

export function MembersPage() {
  const { organizationId } = useParams<{ organizationId: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const queryClient = useQueryClient();

  const page = Number(searchParams.get("page") ?? "1");

  const members = useOrganizationsMembersList(organizationId!, { page, page_size: PAGE_SIZE });
  const invitations = useOrganizationsInvitationsList(organizationId!, { page_size: 50 });

  const updateRole = useOrganizationsMembersPartialUpdate();
  const removeMember = useOrganizationsMembersDestroy();
  const revokeInvitation = useOrganizationsInvitationsDestroy();

  const invalidateMembers = () =>
    void queryClient.invalidateQueries({
      queryKey: getOrganizationsMembersListQueryKey(organizationId!),
    });

  const handleRoleChange = (membershipId: string, role: RoleEnum) => {
    updateRole.mutate(
      { organizationId: organizationId!, membershipId, data: { role } },
      {
        onSuccess: () => {
          toast.success("Role updated");
          invalidateMembers();
        },
        onError: () => toast.error("That member must keep at least one owner in the organization."),
      },
    );
  };

  const handleRemove = (membershipId: string) => {
    removeMember.mutate(
      { organizationId: organizationId!, membershipId },
      {
        onSuccess: () => {
          toast.success("Member removed");
          invalidateMembers();
        },
        onError: () => toast.error("An organization must keep at least one owner."),
      },
    );
  };

  const handleRevoke = (invitationId: string) => {
    revokeInvitation.mutate(
      { organizationId: organizationId!, invitationId },
      {
        onSuccess: () => {
          toast.success("Invitation revoked");
          void queryClient.invalidateQueries({
            queryKey: getOrganizationsInvitationsListQueryKey(organizationId!),
          });
        },
        onError: () => toast.error("Could not revoke the invitation."),
      },
    );
  };

  const pendingInvitations = invitations.data?.results.filter((i) => !i.accepted_at) ?? [];

  return (
    <div className="flex flex-col gap-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="font-display text-2xl font-semibold">Team</h1>
          <p className="text-muted-foreground">
            Manage who can edit and scan for this organization.
          </p>
        </div>
        <InviteMemberDialog organizationId={organizationId!} />
      </div>

      <div className="flex flex-col gap-4">
        <h2 className="font-display text-lg font-semibold">Members</h2>
        {members.data && (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Email</TableHead>
                  <TableHead>Role</TableHead>
                  <TableHead>Member since</TableHead>
                  <TableHead />
                </TableRow>
              </TableHeader>
              <TableBody>
                {members.data.results.map((member) => (
                  <TableRow key={member.id}>
                    <TableCell>{member.email}</TableCell>
                    <TableCell>
                      <Select
                        value={member.role}
                        onValueChange={(value) => handleRoleChange(member.id, value as RoleEnum)}
                      >
                        <SelectTrigger className="w-36">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="owner">Owner</SelectItem>
                          <SelectItem value="manager">Manager</SelectItem>
                          <SelectItem value="scanner">Scanner</SelectItem>
                        </SelectContent>
                      </Select>
                    </TableCell>
                    <TableCell>{new Date(member.created_at).toLocaleDateString()}</TableCell>
                    <TableCell>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleRemove(member.id)}
                        isLoading={removeMember.isPending}
                      >
                        Remove
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <PaginationControls
              page={page}
              pageSize={PAGE_SIZE}
              count={members.data.count}
              onPageChange={(nextPage) => {
                const next = new URLSearchParams(searchParams);
                next.set("page", String(nextPage));
                setSearchParams(next);
              }}
            />
          </>
        )}
      </div>

      {pendingInvitations.length > 0 && (
        <div className="flex flex-col gap-4">
          <h2 className="font-display text-lg font-semibold">Pending invitations</h2>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Email</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>Expires</TableHead>
                <TableHead />
              </TableRow>
            </TableHeader>
            <TableBody>
              {pendingInvitations.map((invitation) => (
                <TableRow key={invitation.id}>
                  <TableCell>{invitation.email}</TableCell>
                  <TableCell>
                    <Badge variant="outline">{invitation.role}</Badge>
                  </TableCell>
                  <TableCell>{new Date(invitation.expires_at).toLocaleDateString()}</TableCell>
                  <TableCell>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Revoke invitation"
                      onClick={() => handleRevoke(invitation.id)}
                    >
                      <X className="size-4" />
                    </Button>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
