import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";

import { useOrganizationsCreate } from "@/api/generated/organizations/organizations";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  type CreateOrganizationInput,
  createOrganizationSchema,
} from "@/features/organizer/types/schemas";

interface CreateOrganizationDialogProps {
  onCreated: (organizationId: string) => void;
  trigger?: React.ReactNode;
}

export function CreateOrganizationDialog({ onCreated, trigger }: CreateOrganizationDialogProps) {
  const [open, setOpen] = useState(false);
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<CreateOrganizationInput>({ resolver: zodResolver(createOrganizationSchema) });
  const createOrganization = useOrganizationsCreate();

  const onSubmit = handleSubmit((data) => {
    createOrganization.mutate(
      { data },
      {
        onSuccess: (organization) => {
          toast.success(`${organization.name} created`);
          reset();
          setOpen(false);
          onCreated(organization.id);
        },
        onError: () => toast.error("Could not create the organization. Try again."),
      },
    );
  });

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger ?? <Button>New organization</Button>}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>New organization</DialogTitle>
          <DialogDescription>Give it a name you can recognize later.</DialogDescription>
        </DialogHeader>
        <form onSubmit={onSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="org-name">Name</Label>
            <Input id="org-name" {...register("name")} autoFocus />
            {errors.name && <p className="text-sm text-destructive">{errors.name.message}</p>}
          </div>
          <DialogFooter>
            <Button type="submit" isLoading={createOrganization.isPending}>
              Create
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
