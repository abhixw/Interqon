import { Link } from "react-router";
import { EmptyState } from "../components/States";

export default function NotFoundPage() {
  return (
    <EmptyState title="Page not found" action={<Link to="/" className="btn-primary">Go to dashboard</Link>}>
      The page you're looking for doesn't exist.
    </EmptyState>
  );
}
