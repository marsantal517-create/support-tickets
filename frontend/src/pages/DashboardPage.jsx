import React, { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth, API } from "@/App";
import axios from "axios";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend
} from "recharts";
import {
  Ticket,
  Clock,
  CheckCircle2,
  AlertCircle,
  ArrowRight,
  Plus,
  FileText,
  TrendingUp
} from "lucide-react";
import { toast } from "sonner";

const STATUS_COLORS = {
  "Nuevo": "#3B82F6",
  "En Proceso": "#F59E0B",
  "Pendiente": "#8B5CF6",
  "Resuelto": "#10B981",
  "Cerrado": "#64748B"
};

const PRIORITY_COLORS = {
  "Crítica": "#EF4444",
  "Alta": "#F59E0B",
  "Media": "#3B82F6",
  "Baja": "#10B981"
};

const DashboardPage = () => {
  const { user, token } = useAuth();
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API}/stats`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setStats(response.data);
    } catch (error) {
      toast.error("Error al cargar estadísticas");
    } finally {
      setLoading(false);
    }
  };

  const getStatusData = () => {
    if (!stats) return [];
    return Object.entries(stats.by_status).map(([name, value]) => ({
      name,
      value,
      fill: STATUS_COLORS[name]
    }));
  };

  const getPriorityData = () => {
    if (!stats) return [];
    return Object.entries(stats.by_priority).map(([name, value]) => ({
      name,
      value,
      fill: PRIORITY_COLORS[name]
    }));
  };

  const getStatusBadgeClass = (status) => {
    const classes = {
      "Nuevo": "status-nuevo",
      "En Proceso": "status-en-proceso",
      "Pendiente": "status-pendiente",
      "Resuelto": "status-resuelto",
      "Cerrado": "status-cerrado"
    };
    return classes[status] || "";
  };

  const getPriorityBadgeClass = (priority) => {
    const classes = {
      "Crítica": "priority-critica",
      "Alta": "priority-alta",
      "Media": "priority-media",
      "Baja": "priority-baja"
    };
    return classes[priority] || "";
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-[#0F67B1]"></div>
      </div>
    );
  }

  return (
    <div className="space-y-8 animate-fade-in" data-testid="dashboard-page">
      {/* Welcome Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-black text-slate-900 font-['Chivo']">
            Dashboard
          </h1>
          <p className="text-slate-500 mt-1">
            Resumen de actividad del sistema de tickets
          </p>
        </div>
        <Button
          onClick={() => navigate("/tickets/new")}
          className="bg-[#0F67B1] hover:bg-[#0d5a9c]"
          data-testid="new-ticket-btn"
        >
          <Plus className="h-5 w-5 mr-2" />
          Nuevo Ticket
        </Button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card className="stat-card" data-testid="stat-total">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Total Tickets</p>
                <p className="text-3xl font-bold text-slate-900 mt-1">
                  {stats?.total_tickets || 0}
                </p>
              </div>
              <div className="h-12 w-12 bg-[#0F67B1]/10 rounded-lg flex items-center justify-center">
                <Ticket className="h-6 w-6 text-[#0F67B1]" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-new">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Nuevos</p>
                <p className="text-3xl font-bold text-blue-600 mt-1">
                  {stats?.by_status?.["Nuevo"] || 0}
                </p>
              </div>
              <div className="h-12 w-12 bg-blue-100 rounded-lg flex items-center justify-center">
                <FileText className="h-6 w-6 text-blue-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-in-progress">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">En Proceso</p>
                <p className="text-3xl font-bold text-amber-600 mt-1">
                  {stats?.by_status?.["En Proceso"] || 0}
                </p>
              </div>
              <div className="h-12 w-12 bg-amber-100 rounded-lg flex items-center justify-center">
                <Clock className="h-6 w-6 text-amber-600" />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="stat-card" data-testid="stat-resolved">
          <CardContent className="p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Resueltos</p>
                <p className="text-3xl font-bold text-emerald-600 mt-1">
                  {stats?.by_status?.["Resuelto"] || 0}
                </p>
              </div>
              <div className="h-12 w-12 bg-emerald-100 rounded-lg flex items-center justify-center">
                <CheckCircle2 className="h-6 w-6 text-emerald-600" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Status Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg font-semibold flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-[#0F67B1]" />
              Tickets por Estado
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={getStatusData()} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" horizontal={true} vertical={false} />
                  <XAxis type="number" />
                  <YAxis dataKey="name" type="category" width={100} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                    {getStatusData().map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.fill} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Priority Chart */}
        <Card>
          <CardHeader>
            <CardTitle className="text-lg font-semibold flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-[#0F67B1]" />
              Tickets por Prioridad
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="h-[300px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={getPriorityData()}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={2}
                    dataKey="value"
                    label={({ name, value }) => `${name}: ${value}`}
                  >
                    {getPriorityData().map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.fill} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Recent Tickets */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="text-lg font-semibold">Tickets Recientes</CardTitle>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => navigate("/tickets")}
            className="text-[#0F67B1]"
            data-testid="view-all-tickets-btn"
          >
            Ver todos
            <ArrowRight className="h-4 w-4 ml-1" />
          </Button>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {stats?.recent_tickets?.length > 0 ? (
              stats.recent_tickets.map((ticket) => (
                <div
                  key={ticket.id}
                  className="flex items-center justify-between p-4 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors cursor-pointer"
                  onClick={() => navigate(`/tickets/${ticket.id}`)}
                  data-testid={`recent-ticket-${ticket.ticket_number}`}
                >
                  <div className="flex items-center gap-4">
                    <div className="hidden sm:flex h-10 w-10 bg-white rounded-lg items-center justify-center border border-slate-200">
                      <Ticket className="h-5 w-5 text-slate-400" />
                    </div>
                    <div>
                      <p className="font-medium text-slate-900">{ticket.title}</p>
                      <p className="text-sm text-slate-500">
                        {ticket.ticket_number} • {ticket.created_by?.name}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      variant="outline"
                      className={`${getPriorityBadgeClass(ticket.priority)} border`}
                    >
                      {ticket.priority}
                    </Badge>
                    <Badge
                      variant="outline"
                      className={`${getStatusBadgeClass(ticket.status)} border`}
                    >
                      {ticket.status}
                    </Badge>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-center py-8 text-slate-500">
                No hay tickets recientes
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default DashboardPage;
